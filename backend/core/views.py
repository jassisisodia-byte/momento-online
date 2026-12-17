import json
import logging
import mimetypes
from datetime import date
from decimal import Decimal, InvalidOperation
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.password_validation import validate_password
from django.core.validators import validate_email
from django.core import signing
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.http import FileResponse, Http404, JsonResponse
from django.utils import timezone
from django.utils.http import urlsafe_base64_decode
from rest_framework import generics, permissions, status
from rest_framework.authtoken.models import Token
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from .models import ContactMessage, NewsletterSubscriber, Order, StoryEntry, UserProfile, DeveloperSettings, Product
from .serializers import StoryEntrySerializer, UserProfileSerializer
from .emails import send_password_reset, send_verification

User = get_user_model()


def service_home(request):
    """Friendly landing response for the Django server root."""
    return JsonResponse({
        "service": "Momento API",
        "message": "The Momento backend is running.",
        "admin": "/admin/",
        "developer": "/developer/",
        "api": "/api/",
        "website": "http://127.0.0.1:5500/",
    })


def api_index(request):
    """List the available API endpoints."""
    return JsonResponse({
        "contact": "/api/contact/",
        "newsletter": "/api/newsletter/",
        "register": "/api/auth/register/",
        "login": "/api/auth/login/",
        "logout": "/api/auth/logout/",
        "profile": "/api/auth/profile/",
        "verify_email": "/api/auth/verify-email/",
        "resend_verification": "/api/auth/verify-email/resend/",
        "password_reset": "/api/auth/password-reset/",
        "password_reset_confirm": "/api/auth/password-reset/confirm/",
        "export_data": "/api/auth/data-export/",
        "delete_account": "/api/auth/account/",
        "stories": "/api/stories/",
        "orders": "/api/orders/",
        "store_config": "/api/store/config/",
        "create_payment": "/api/orders/<order_id>/payment/",
        "verify_razorpay_payment": "/api/orders/<order_id>/payment/verify/",
        "confirm_stripe_payment": "/api/payments/stripe/confirm/",
        "razorpay_webhook": "/api/payments/webhooks/razorpay/",
        "stripe_webhook": "/api/payments/webhooks/stripe/",
    })

def profile(user, request=None):
    user_profile, _ = UserProfile.objects.get_or_create(user=user)
    serializer = UserProfileSerializer(user_profile, context={"request": request})
    return {"id": user.pk, **serializer.data}

def request_data(request):
    if isinstance(request.data, dict):
        return request.data
    return {}

@api_view(["POST"])
def contact(request):
    data = request_data(request)
    required = ("name", "email", "topic", "message")
    if any(not str(data.get(key, "")).strip() for key in required):
        return Response({"success": False, "message": "Please complete all fields."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        validate_email(data["email"])
    except ValidationError:
        return Response({"success": False, "message": "Enter a valid email address."}, status=status.HTTP_400_BAD_REQUEST)
    ContactMessage.objects.create(**{key: str(data[key]).strip() for key in required})
    return Response({"success": True, "message": "Thank you for contacting Momento. Our support team will reply shortly."}, status=status.HTTP_201_CREATED)

@api_view(["POST"])
def newsletter(request):
    email = str(request_data(request).get("email", "")).strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        return Response({"success": False, "message": "Enter a valid email address."}, status=status.HTTP_400_BAD_REQUEST)
    _, created = NewsletterSubscriber.objects.get_or_create(email=email)
    message = "Welcome to Momento! You are subscribed." if created else "This email is already subscribed."
    return Response({"success": True, "message": message}, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)

@api_view(["POST"])
@throttle_classes([ScopedRateThrottle])
def register(request):
    data = request_data(request)
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    if not name or not email or not password:
        return Response({"success": False, "message": "Name, email, and password are required."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        validate_email(email)
    except ValidationError:
        return Response({"success": False, "message": "Enter a valid email address."}, status=status.HTTP_400_BAD_REQUEST)
    if len(email) > 150 or len(name) > 150:
        return Response({"success": False, "message": "Please check the length of your name and email."}, status=status.HTTP_400_BAD_REQUEST)
    if User.objects.filter(email__iexact=email).exists():
        return Response({"success": False, "message": "An account with this email already exists."}, status=status.HTTP_409_CONFLICT)
    first, _, last = name.partition(" ")
    candidate = User(username=email, email=email, first_name=first, last_name=last)
    try:
        validate_password(password, user=candidate)
    except ValidationError as exc:
        return Response({"success": False, "message": " ".join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)
    try:
        user = User.objects.create_user(username=email, email=email, password=password, first_name=first, last_name=last)
    except IntegrityError:
        return Response({"success": False, "message": "An account with this email already exists."}, status=status.HTTP_409_CONFLICT)
    user_profile, _ = UserProfile.objects.get_or_create(user=user)
    user_profile.email_verification_required = True
    user_profile.save(update_fields=("email_verification_required", "updated_at"))
    try:
        send_verification(user, request)
    except Exception:
        logging.getLogger(__name__).exception("Unable to send Momento verification email")
    return Response({"success": True, "requires_verification": True,
                     "message": "Account created. Check your email for a verification link before signing in."},
                    status=status.HTTP_201_CREATED)


@api_view(["POST"])
@throttle_classes([ScopedRateThrottle])
def login(request):
    data = request_data(request)
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    # Use the same authentication path for unknown and known users to reduce account enumeration timing.
    user = authenticate(request, username=email, password=password)
    if not user or not user.email:
        return Response({"success": False, "message": "Email or password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
    user_profile, _ = UserProfile.objects.get_or_create(user=user)
    if user_profile.email_verification_required and not user_profile.email_verified_at:
        return Response({"success": False, "message": "Please verify your email before signing in."}, status=status.HTTP_403_FORBIDDEN)
    Token.objects.filter(user=user).delete()
    token = Token.objects.create(user=user)
    response = Response({"success": True, "token": token.key, "user": profile(user, request)})
    response["Cache-Control"] = "no-store"
    return response

register.throttle_scope = "auth_register"
login.throttle_scope = "auth_login"

@api_view(["GET", "PATCH"])
@permission_classes([permissions.IsAuthenticated])
def user_profile(request):
    user_profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == "GET":
        response = Response({"success": True, "user": profile(request.user, request)})
        response["Cache-Control"] = "no-store"
        return response
    serializer = UserProfileSerializer(user_profile, data=request.data, partial=True, context={"request": request})
    if not serializer.is_valid():
        return Response({"success": False, "errors": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    response = Response({"success": True, "user": profile(request.user, request)})
    response["Cache-Control"] = "no-store"
    return response


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def profile_avatar(request):
    try:
        payload = signing.loads(request.query_params.get("token", ""), salt="momento-private-profile-avatar", max_age=60 * 60)
        user_profile = UserProfile.objects.get(user_id=payload.get("user_id"))
    except (signing.BadSignature, signing.SignatureExpired, UserProfile.DoesNotExist, TypeError, ValueError):
        raise Http404("Profile image is unavailable or its link has expired.")
    if not user_profile.avatar:
        raise Http404("No profile image has been uploaded.")
    content_type = mimetypes.guess_type(user_profile.avatar.name)[0] or "application/octet-stream"
    response = FileResponse(user_profile.avatar.open("rb"), content_type=content_type)
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@api_view(["POST"])
@throttle_classes([ScopedRateThrottle])
def verify_email(request):
    token_value = str(request_data(request).get("token", ""))
    try:
        payload = signing.loads(token_value, salt="momento-email-verification", max_age=24 * 60 * 60)
        user = User.objects.get(pk=payload.get("user_id"), email__iexact=payload.get("email", ""))
    except (signing.BadSignature, signing.SignatureExpired, User.DoesNotExist, TypeError, ValueError):
        return Response({"success": False, "message": "This verification link is invalid or has expired."}, status=status.HTTP_400_BAD_REQUEST)
    user_profile, _ = UserProfile.objects.get_or_create(user=user)
    user_profile.email_verified_at = timezone.now()
    user_profile.email_verification_required = False
    user_profile.save(update_fields=("email_verified_at", "email_verification_required", "updated_at"))
    return Response({"success": True, "message": "Your email is verified. You can now sign in."})

verify_email.throttle_scope = "auth_email"


@api_view(["POST"])
@throttle_classes([ScopedRateThrottle])
def resend_verification(request):
    email = str(request_data(request).get("email", "")).strip().lower()
    user = User.objects.filter(email__iexact=email).first()
    if user:
        user_profile, _ = UserProfile.objects.get_or_create(user=user)
        if user_profile.email_verification_required and not user_profile.email_verified_at:
            try:
                send_verification(user, request)
            except Exception:
                logging.getLogger(__name__).exception("Unable to resend Momento verification email")
    return Response({"success": True, "message": "If the account needs verification, an email will be sent shortly."})

resend_verification.throttle_scope = "auth_email"


@api_view(["POST"])
@throttle_classes([ScopedRateThrottle])
def password_reset_request(request):
    email = str(request_data(request).get("email", "")).strip().lower()
    user = User.objects.filter(email__iexact=email, is_active=True).first()
    if user:
        try:
            send_password_reset(user, request)
        except Exception:
            logging.getLogger(__name__).exception("Unable to send Momento password reset email")
    return Response({"success": True, "message": "If an account matches that email, password reset instructions will be sent."})

password_reset_request.throttle_scope = "auth_email"


@api_view(["POST"])
@throttle_classes([ScopedRateThrottle])
def password_reset_confirm(request):
    data = request_data(request)
    try:
        user_id = urlsafe_base64_decode(str(data.get("uid", ""))).decode()
        user = User.objects.get(pk=user_id, is_active=True)
    except (ValueError, TypeError, User.DoesNotExist):
        return Response({"success": False, "message": "This password reset link is invalid or expired."}, status=status.HTTP_400_BAD_REQUEST)
    token_value, password = str(data.get("token", "")), str(data.get("password", ""))
    if not default_token_generator.check_token(user, token_value):
        return Response({"success": False, "message": "This password reset link is invalid or expired."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        validate_password(password, user=user)
    except ValidationError as exc:
        return Response({"success": False, "message": " ".join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)
    user.set_password(password)
    user.save(update_fields=("password",))
    Token.objects.filter(user=user).delete()
    return Response({"success": True, "message": "Password updated. You can now sign in."})

password_reset_confirm.throttle_scope = "auth_email"


@api_view(["GET"])
@permission_classes([permissions.IsAuthenticated])
def export_account_data(request):
    user = request.user
    try:
        profile_data = UserProfileSerializer(user.profile, context={"request": request}).data
    except UserProfile.DoesNotExist:
        profile_data = {"name": user.get_full_name(), "email": user.email}
    data = {
        "account": {"id": user.pk, "name": user.get_full_name(), "email": user.email,
                    "joined_at": user.date_joined.isoformat(), "profile": profile_data},
        "stories": [{"id": story.pk, "prompt_title": story.prompt_title, "transcript": story.transcript,
                     "audio_url": StoryEntrySerializer(story, context={"request": request}).data["audio_url"],
                     "photo_url": StoryEntrySerializer(story, context={"request": request}).data["photo_url"],
                     "created_at": story.created_at.isoformat()} for story in user.stories.all()],
        "contact_messages": [{"topic": row.topic, "message": row.message, "created_at": row.created_at.isoformat()} for row in ContactMessage.objects.filter(email__iexact=user.email)],
        "newsletter_subscription": NewsletterSubscriber.objects.filter(email__iexact=user.email).exists(),
        "orders": [{"id": order.pk, "items": order.items_json, "total": str(order.total_amount),
                    "status": order.status, "payment_status": order.payment_status,
                    "shipping_address": order.shipping_address,
                    "created_at": order.created_at.isoformat()} for order in user.orders.all()],
    }
    response = JsonResponse(data)
    response["Content-Disposition"] = 'attachment; filename="momento-account-export.json"'
    response["Cache-Control"] = "no-store"
    return response


@api_view(["DELETE"])
@permission_classes([permissions.IsAuthenticated])
@throttle_classes([ScopedRateThrottle])
def delete_account(request):
    password = str(request_data(request).get("password", ""))
    if not password or not request.user.check_password(password):
        return Response({"success": False, "message": "Enter your current password to confirm account deletion."}, status=status.HTTP_400_BAD_REQUEST)
    user = request.user
    user_id = user.pk
    for story in user.stories.all():
        if story.audio_file:
            story.audio_file.delete(save=False)
        if story.photo:
            story.photo.delete(save=False)
    try:
        user_profile = user.profile
        if user_profile.avatar:
            user_profile.avatar.delete(save=False)
    except UserProfile.DoesNotExist:
        pass
    user.orders.update(user=None, customer_email=f"deleted-{user_id}@example.invalid", shipping_address={})
    ContactMessage.objects.filter(email__iexact=user.email).delete()
    NewsletterSubscriber.objects.filter(email__iexact=user.email).delete()
    Token.objects.filter(user=user).delete()
    user.delete()
    return Response({"success": True, "message": "Your account and personal story data have been deleted."})

delete_account.throttle_scope = "account_sensitive"


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def logout(request):
    request.auth.delete()
    return Response({"success": True, "message": "You have been logged out."})

class StoryListCreateView(generics.ListCreateAPIView):
    serializer_class = StoryEntrySerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        return StoryEntry.objects.filter(user=self.request.user).order_by("-created_at")

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class StoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = StoryEntrySerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get_queryset(self):
        return StoryEntry.objects.filter(user=self.request.user)

@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def story_media(request, pk, kind):
    try:
        payload = signing.loads(request.query_params.get("token", ""), salt="momento-private-story-media", max_age=60 * 60)
        if payload.get("story_id") != pk or payload.get("kind") != kind:
            raise signing.BadSignature("Media token does not match this resource.")
        story = StoryEntry.objects.get(pk=pk, user_id=payload.get("user_id"))
    except (signing.BadSignature, signing.SignatureExpired, StoryEntry.DoesNotExist, TypeError, ValueError):
        raise Http404("Story media is unavailable or its link has expired.")
    media_file = getattr(story, kind, None) if kind in ("audio_file", "photo") else None
    if not media_file:
        raise Http404("Story media was not found.")
    content_type = mimetypes.guess_type(media_file.name)[0] or "application/octet-stream"
    response = FileResponse(media_file.open("rb"), content_type=content_type)
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@api_view(["GET"])
@permission_classes([permissions.AllowAny])
def store_config(request):
    config = DeveloperSettings.current()
    products = list(Product.objects.filter(is_active=True).values("id", "name", "slug", "category", "description", "price", "image_url", "is_featured", "sort_order"))
    prices = {item["name"]: str(item["price"]) for item in products}
    gateways = []
    if config.razorpay_enabled and config.razorpay_key_id and config.razorpay_secret_encrypted:
        gateways.append({"id": "razorpay", "name": "Razorpay", "key_id": config.razorpay_key_id})
    if config.stripe_enabled and config.stripe_publishable_key and config.stripe_secret_encrypted:
        gateways.append({"id": "stripe", "name": "Stripe", "publishable_key": config.stripe_publishable_key})
    return Response({"currency": config.store_currency, "prices": prices, "products": products, "gateways": gateways, "payment_mode": config.payment_mode})


class OrderListView(generics.ListAPIView):
    permission_classes = [permissions.IsAuthenticated]

    def list(self, request, *args, **kwargs):
        orders = request.user.orders.all().order_by("-created_at")
        result = [{"id": order.pk, "items": order.items_json, "total_amount": str(order.total_amount), "currency": order.currency,
                   "status": order.status, "payment_status": order.payment_status,
                   "shipping_address": order.shipping_address, "created_at": order.created_at.isoformat()}
                  for order in orders]
        response = Response(result)
        response["Cache-Control"] = "no-store"
        return response


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def create_order(request):
    payload = request_data(request)
    items = payload.get("items")
    if isinstance(items, str):
        try:
            items = json.loads(items)
        except json.JSONDecodeError:
            items = None
    if not isinstance(items, list) or not items:
        return Response({"success": False, "message": "Your order must contain at least one item."}, status=status.HTTP_400_BAD_REQUEST)
    details = payload.get("checkout_details")
    if not isinstance(details, dict):
        return Response({"success": False, "message": "Add the storyteller and delivery details before saving your order."}, status=status.HTTP_400_BAD_REQUEST)
    recipient = details.get("recipient", {})
    address_data = details.get("address", {})
    if not isinstance(recipient, dict) or not isinstance(address_data, dict):
        return Response({"success": False, "message": "Check the recipient and shipping details."}, status=status.HTTP_400_BAD_REQUEST)

    def clean_checkout_value(value, max_length):
        return value.strip()[:max_length] if isinstance(value, str) else ""

    storyteller = clean_checkout_value(details.get("storyteller"), 20)
    recipient_info = {
        "first_name": clean_checkout_value(recipient.get("first_name"), 100),
        "last_name": clean_checkout_value(recipient.get("last_name"), 100),
        "email": clean_checkout_value(recipient.get("email"), 254).lower(),
        "phone": clean_checkout_value(recipient.get("phone"), 32),
    }
    shipping = {
        "address_line_1": clean_checkout_value(address_data.get("address_line_1"), 255),
        "address_line_2": clean_checkout_value(address_data.get("address_line_2"), 255),
        "city": clean_checkout_value(address_data.get("city"), 120),
        "state_region": clean_checkout_value(address_data.get("state_region"), 120),
        "postal_code": clean_checkout_value(address_data.get("postal_code"), 24),
        "country": clean_checkout_value(address_data.get("country"), 120),
    }
    if storyteller not in ("self", "loved_one") or not all((recipient_info["first_name"], recipient_info["last_name"], recipient_info["email"], shipping["address_line_1"], shipping["city"], shipping["postal_code"], shipping["country"])):
        return Response({"success": False, "message": "Complete the required recipient and delivery fields."}, status=status.HTTP_400_BAD_REQUEST)
    try:
        validate_email(recipient_info["email"])
    except ValidationError:
        return Response({"success": False, "message": "Enter a valid recipient email address."}, status=status.HTTP_400_BAD_REQUEST)
    delivery_date = clean_checkout_value(details.get("delivery_date"), 10)
    if delivery_date:
        try:
            requested_date = date.fromisoformat(delivery_date)
        except ValueError:
            return Response({"success": False, "message": "Choose a valid requested delivery date."}, status=status.HTTP_400_BAD_REQUEST)
        if requested_date < timezone.localdate():
            return Response({"success": False, "message": "The requested delivery date cannot be in the past."}, status=status.HTTP_400_BAD_REQUEST)

    config = DeveloperSettings.current()
    product_catalog = {product.name: product for product in Product.objects.filter(is_active=True)}
    normalized, total = [], Decimal("0.00")
    try:
        for item in items:
            title, quantity = str(item.get("title", "")), int(item.get("qty", 0))
            if title not in product_catalog or quantity < 1 or quantity > 10:
                raise ValueError
            price = product_catalog[title].price
            normalized.append({"title": title, "price": str(price), "qty": quantity})
            total += price * quantity
    except (AttributeError, TypeError, ValueError):
        return Response({"success": False, "message": "One or more cart items are invalid. Refresh and try again."}, status=status.HTTP_400_BAD_REQUEST)

    promo_code = clean_checkout_value(payload.get("promo_code"), 80).upper()
    if promo_code and promo_code != "HOLIDAY15":
        return Response({"success": False, "message": "That promo code is not valid."}, status=status.HTTP_400_BAD_REQUEST)
    has_eligible_book = any(product_catalog[item["title"]].category in (Product.Category.LIFE_STORY, Product.Category.BABY_BOOK) for item in normalized)
    if promo_code and not has_eligible_book:
        return Response({"success": False, "message": "HOLIDAY15 applies to a Life Story Book or Baby Book."}, status=status.HTTP_400_BAD_REQUEST)
    if promo_code:
        discount = min(Decimal("15.00"), total)
        normalized.append({"title": "HOLIDAY15 discount", "price": str(-discount), "qty": 1, "type": "discount"})
        total -= discount

    shipping_address = {
        "storyteller": storyteller,
        "recipient": recipient_info,
        **shipping,
        "gift_from": clean_checkout_value(details.get("gift_from"), 150),
        "gift_message": clean_checkout_value(details.get("gift_message"), 500),
        "delivery_date": delivery_date,
    }
    order = Order.objects.create(user=request.user, customer_email=request.user.email, items_json=normalized,
        total_amount=total, currency=config.store_currency, shipping_address=shipping_address,
        promo_code=promo_code,
        status=Order.Status.PENDING, payment_status="not_configured")
    return Response({"success": True,
        "message": "Order saved. Choose a configured payment method to continue.",
        "order_id": order.pk, "status": order.status, "payment_status": order.payment_status},
        status=status.HTTP_201_CREATED)
