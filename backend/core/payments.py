"""Hosted payment sessions and signed callbacks for Razorpay and Stripe."""
import hashlib
import hmac
import json
import logging
import time
from decimal import Decimal
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from django.conf import settings
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework import permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response

from .models import DeveloperSettings, Order, PaymentAttempt

log = logging.getLogger(__name__)


def _minor(amount):
    return int((Decimal(amount) * 100).quantize(Decimal("1")))


def _request(url, data, headers=None, basic_auth=None, form_encoded=False):
    body = urlencode(data).encode() if form_encoded else json.dumps(data).encode()
    content_type = "application/x-www-form-urlencoded" if form_encoded else "application/json"
    request = Request(url, data=body, headers={"Content-Type": content_type, **(headers or {})})
    if basic_auth:
        import base64
        request.add_header("Authorization", "Basic " + base64.b64encode((basic_auth[0] + ":" + basic_auth[1]).encode()).decode())
    try:
        with urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode())
    except HTTPError as error:
        response_body = error.read().decode("utf-8", errors="replace")
        try:
            error_data = json.loads(response_body).get("error", {})
            reason = error_data.get("description") or error_data.get("reason") or error_data.get("code")
        except (AttributeError, json.JSONDecodeError):
            reason = ""
        raise RuntimeError(f"Payment provider returned HTTP {error.code}" + (f": {reason}" if reason else "")) from error


def _get(url, headers=None):
    request = Request(url, headers=headers or {}, method="GET")
    with urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode())


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def create_payment(request, order_id):
    config = DeveloperSettings.current()
    attempt = None
    try:
        order = Order.objects.get(pk=order_id, user=request.user)
    except Order.DoesNotExist:
        return Response({"message": "Order not found."}, status=404)
    if order.payment_status == "paid" or order.status != Order.Status.PENDING:
        return Response({"message": "This order is not awaiting payment."}, status=400)
    provider = str(request.data.get("provider", ""))
    currency = order.currency.lower()
    amount = _minor(order.total_amount)
    frontend = settings.MOMENTO_FRONTEND_URL.rstrip("/")
    try:
        if provider == "razorpay" and config.razorpay_enabled and config.razorpay_key_id:
            secret = config.get_razorpay_secret()
            if not secret: raise ValueError("Razorpay secret is missing.")
            attempt = PaymentAttempt.objects.create(order=order, provider=provider, amount_minor=amount, currency=order.currency)
            result = _request("https://api.razorpay.com/v1/orders", {"amount": amount, "currency": order.currency, "receipt": f"momento-{order.pk}-{attempt.pk}", "notes": {"momento_order_id": str(order.pk)}}, basic_auth=(config.razorpay_key_id, secret))
            attempt.provider_order_id = result["id"]
            attempt.save(update_fields=["provider_order_id", "updated_at"])
            order.payment_status = "awaiting_payment"; order.save(update_fields=["payment_status"])
            return Response({"provider": provider, "key_id": config.razorpay_key_id, "order_id": result["id"], "amount": amount, "currency": order.currency, "name": config.company_name, "description": f"Momento order #{order.pk}", "email": order.customer_email, "mode": config.payment_mode})
        if provider == "stripe" and config.stripe_enabled:
            secret = config.get_stripe_secret()
            if not secret: raise ValueError("Stripe secret is missing.")
            attempt = PaymentAttempt.objects.create(order=order, provider=provider, amount_minor=amount, currency=order.currency)
            data = {"mode": "payment", "success_url": f"{frontend}/orders.html?payment=success&order_id={order.pk}&session_id={{CHECKOUT_SESSION_ID}}", "cancel_url": f"{frontend}/checkout.html?payment=cancelled", "client_reference_id": str(order.pk), "customer_email": order.customer_email, "metadata[order_id]": str(order.pk), "line_items[0][price_data][currency]": currency, "line_items[0][price_data][unit_amount]": str(amount), "line_items[0][price_data][product_data][name]": f"Momento order #{order.pk}", "line_items[0][quantity]": "1"}
            result = _request("https://api.stripe.com/v1/checkout/sessions", data, headers={"Authorization": "Bearer " + secret}, form_encoded=True)
            attempt.provider_order_id = result["id"]; attempt.save(update_fields=["provider_order_id", "updated_at"])
            order.payment_status = "awaiting_payment"; order.save(update_fields=["payment_status"])
            return Response({"provider": provider, "checkout_url": result["url"], "session_id": result["id"], "mode": config.payment_mode})
    except Exception as exc:
        if attempt is not None:
            PaymentAttempt.objects.filter(pk=attempt.pk).update(status="failed")
        log.exception("Payment session creation failed for order %s", order.pk)
        return Response({"message": "Could not start payment. Check gateway settings and try again."}, status=502)
    return Response({"message": "That payment gateway is disabled or missing credentials."}, status=400)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def verify_razorpay_payment(request, order_id):
    config = DeveloperSettings.current()
    try:
        order = Order.objects.get(pk=order_id, user=request.user)
        provider_order_id = request.data["razorpay_order_id"]
        payment_id = request.data["razorpay_payment_id"]
        signature = request.data["razorpay_signature"]
        attempt = PaymentAttempt.objects.get(order=order, provider="razorpay", provider_order_id=provider_order_id)
        expected = hmac.new(config.get_razorpay_secret().encode(), f"{provider_order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected, signature): return Response({"message": "Payment signature did not verify."}, status=400)
        payment = _get("https://api.razorpay.com/v1/payments/" + payment_id, headers={"Authorization": "Basic " + __import__("base64").b64encode((config.razorpay_key_id + ":" + config.get_razorpay_secret()).encode()).decode()})
        if payment.get("order_id") != provider_order_id or payment.get("status") != "captured" or payment.get("amount") != attempt.amount_minor or payment.get("currency") != attempt.currency:
            return Response({"message": "The provider has not confirmed a captured payment for this order."}, status=400)
        with transaction.atomic():
            attempt.provider_payment_id = payment_id; attempt.status = "verified"; attempt.save()
            order.payment_status = "paid"; order.status = Order.Status.PROCESSING; order.save(update_fields=["payment_status", "status"])
        return Response({"success": True, "order_id": order.pk})
    except (Order.DoesNotExist, PaymentAttempt.DoesNotExist, KeyError, ValueError):
        return Response({"message": "Could not verify this payment."}, status=400)
    except Exception:
        log.exception("Razorpay payment verification failed")
        return Response({"message": "Payment verification is temporarily unavailable. Please try again."}, status=502)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def confirm_stripe_session(request):
    config = DeveloperSettings.current()
    session_id = str(request.data.get("session_id", ""))
    try:
        attempt = PaymentAttempt.objects.select_related("order").get(provider="stripe", provider_order_id=session_id, order__user=request.user)
        secret = config.get_stripe_secret()
        result = _get(f"https://api.stripe.com/v1/checkout/sessions/{session_id}", headers={"Authorization": "Bearer " + secret})
        if result.get("payment_status") != "paid" or int(result.get("amount_total", -1)) != attempt.amount_minor or result.get("currency", "").upper() != attempt.currency:
            return Response({"message": "Payment is not confirmed yet."}, status=400)
        with transaction.atomic():
            attempt.provider_payment_id = result.get("payment_intent", ""); attempt.status = "verified"; attempt.save()
            attempt.order.payment_status = "paid"; attempt.order.status = Order.Status.PROCESSING; attempt.order.save(update_fields=["payment_status", "status"])
        return Response({"success": True, "order_id": attempt.order_id})
    except (PaymentAttempt.DoesNotExist, ValueError):
        return Response({"message": "Could not confirm this payment."}, status=400)
    except Exception:
        log.exception("Stripe session confirmation failed")
        return Response({"message": "Payment confirmation is temporarily unavailable. Please refresh shortly."}, status=502)


@csrf_exempt
@require_POST
def razorpay_webhook(request):
    config = DeveloperSettings.current(); secret = config.get_razorpay_webhook_secret()
    signature = request.headers.get("X-Razorpay-Signature", "")
    expected = hmac.new(secret.encode(), request.body, hashlib.sha256).hexdigest() if secret else ""
    if not expected or not hmac.compare_digest(expected, signature): return JsonResponse({"error": "Invalid signature"}, status=400)
    try:
        payload = json.loads(request.body)
        if payload.get("event") == "payment.captured":
            entity = payload["payload"]["payment"]["entity"]
            attempt = PaymentAttempt.objects.get(provider="razorpay", provider_order_id=entity["order_id"], amount_minor=entity["amount"], currency=entity["currency"])
            with transaction.atomic():
                attempt.provider_payment_id = entity["id"]; attempt.status = "verified"; attempt.save()
                Order.objects.filter(pk=attempt.order_id).update(payment_status="paid", status=Order.Status.PROCESSING)
        return JsonResponse({"received": True})
    except (ValueError, KeyError, PaymentAttempt.DoesNotExist): return JsonResponse({"error": "Invalid event"}, status=400)


@csrf_exempt
@require_POST
def stripe_webhook(request):
    config = DeveloperSettings.current(); secret = config.get_stripe_webhook_secret()
    header = request.headers.get("Stripe-Signature", "")
    try:
        parts = dict(item.split("=", 1) for item in header.split(",") if "=" in item)
        timestamp, signature = parts["t"], parts["v1"]
        if abs(time.time() - int(timestamp)) > 300: raise ValueError
        expected = hmac.new(secret.encode(), timestamp.encode() + b"." + request.body, hashlib.sha256).hexdigest()
        if not secret or not hmac.compare_digest(expected, signature): raise ValueError
        payload = json.loads(request.body)
        if payload.get("type") == "checkout.session.completed":
            session = payload["data"]["object"]
            attempt = PaymentAttempt.objects.get(provider="stripe", provider_order_id=session["id"], amount_minor=session["amount_total"], currency=session["currency"].upper())
            if session.get("payment_status") == "paid":
                with transaction.atomic():
                    attempt.provider_payment_id = str(session.get("payment_intent", "")); attempt.status = "verified"; attempt.save()
                    Order.objects.filter(pk=attempt.order_id).update(payment_status="paid", status=Order.Status.PROCESSING)
        return JsonResponse({"received": True})
    except (ValueError, KeyError, PaymentAttempt.DoesNotExist, TypeError): return JsonResponse({"error": "Invalid signature or event"}, status=400)
