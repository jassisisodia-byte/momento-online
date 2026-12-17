from django import forms
from .models import DeveloperSettings


class DeveloperSettingsForm(forms.ModelForm):
    smtp_app_password = forms.CharField(required=False, strip=False, widget=forms.PasswordInput(render_value=False, attrs={"autocomplete": "new-password"}), label="Gmail App Password")
    clear_smtp_password = forms.BooleanField(required=False, label="Remove saved app password")
    test_email = forms.EmailField(required=False, label="Send test email to")
    razorpay_secret = forms.CharField(required=False, strip=False, widget=forms.PasswordInput(render_value=False), label="Razorpay Key Secret")
    razorpay_webhook_secret = forms.CharField(required=False, strip=False, widget=forms.PasswordInput(render_value=False), label="Razorpay webhook secret")
    stripe_secret = forms.CharField(required=False, strip=False, widget=forms.PasswordInput(render_value=False), label="Stripe secret key")
    stripe_webhook_secret = forms.CharField(required=False, strip=False, widget=forms.PasswordInput(render_value=False), label="Stripe webhook secret")
    clear_payment_secrets = forms.BooleanField(required=False, label="Clear saved gateway secrets")
    class Meta:
        model = DeveloperSettings
        fields = ("company_name", "company_domain", "support_email", "outbound_email", "from_name", "email_enabled", "email_provider", "smtp_host", "smtp_port", "smtp_username", "smtp_use_tls", "smtp_use_ssl", "store_currency", "payment_mode", "default_gateway", "razorpay_enabled", "razorpay_key_id", "stripe_enabled", "stripe_publishable_key")
        widgets = {
            "company_name": forms.TextInput(attrs={"class": "vTextField"}),
            "company_domain": forms.TextInput(attrs={"placeholder": "momento.example"}),
            "smtp_port": forms.NumberInput(attrs={"min": 1, "max": 65535}),
        }

    def clean(self):
        cleaned = super().clean()
        provider = cleaned.get("email_provider")
        if provider == DeveloperSettings.EmailProvider.GMAIL:
            cleaned["smtp_host"] = "smtp.gmail.com"
            cleaned["smtp_port"] = 587
            cleaned["smtp_use_tls"] = True
            cleaned["smtp_use_ssl"] = False
        host, port = cleaned.get("smtp_host", "").strip(), cleaned.get("smtp_port")
        if cleaned.get("smtp_use_tls") and cleaned.get("smtp_use_ssl"):
            raise forms.ValidationError("Choose TLS or SSL, not both.")
        if cleaned.get("email_enabled"):
            sender = (cleaned.get("outbound_email") or "").strip().lower()
            username = (cleaned.get("smtp_username") or "").strip().lower()
            if not sender or not username:
                raise forms.ValidationError("Add the sending email and SMTP username before enabling email delivery.")
            if provider == DeveloperSettings.EmailProvider.GMAIL and sender != username:
                self.add_error("outbound_email", "For Gmail SMTP, the sending address must match the Gmail account used to authenticate.")
            if not host or not port:
                raise forms.ValidationError("SMTP host and port are required.")
            has_password = bool(cleaned.get("smtp_app_password") or self.instance.smtp_password_encrypted)
            if cleaned.get("clear_smtp_password"):
                has_password = bool(cleaned.get("smtp_app_password"))
            if not has_password:
                self.add_error("smtp_app_password", "Save an App Password before enabling email delivery.")
        if cleaned.get("razorpay_enabled") and not (cleaned.get("razorpay_key_id") and (cleaned.get("razorpay_secret") or self.instance.razorpay_secret_encrypted) and (cleaned.get("razorpay_webhook_secret") or self.instance.razorpay_webhook_secret_encrypted)):
            self.add_error("razorpay_enabled", "Add the Razorpay Key ID, Key Secret, and webhook secret before enabling Razorpay.")
        if cleaned.get("stripe_enabled") and not (cleaned.get("stripe_publishable_key") and (cleaned.get("stripe_secret") or self.instance.stripe_secret_encrypted) and (cleaned.get("stripe_webhook_secret") or self.instance.stripe_webhook_secret_encrypted)):
            self.add_error("stripe_enabled", "Add the Stripe publishable key, secret key, and webhook secret before enabling Stripe.")
        mode = cleaned.get("payment_mode")
        if cleaned.get("razorpay_enabled") and cleaned.get("razorpay_key_id"):
            expected = "rzp_test_" if mode == "test" else "rzp_live_"
            if not cleaned["razorpay_key_id"].startswith(expected): self.add_error("razorpay_key_id", f"{mode.title()} mode requires a Razorpay Key ID beginning with {expected}.")
        if cleaned.get("stripe_enabled"):
            expected = "test" if mode == "test" else "live"
            publishable = cleaned.get("stripe_publishable_key", "")
            secret_key = cleaned.get("stripe_secret", "") or self.instance.get_stripe_secret()
            if not publishable.startswith("pk_" + expected + "_"): self.add_error("stripe_publishable_key", f"{mode.title()} mode requires a Stripe publishable key beginning with pk_{expected}_ .")
            if secret_key and not secret_key.startswith("sk_" + expected + "_"): self.add_error("stripe_secret", f"{mode.title()} mode requires a Stripe secret key beginning with sk_{expected}_ .")
        return cleaned

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.cleaned_data.get("clear_smtp_password"):
            instance.smtp_password_encrypted = ""
        if self.cleaned_data.get("smtp_app_password"):
            app_password = self.cleaned_data["smtp_app_password"].replace(" ", "").strip()
            instance.set_smtp_password(app_password)
        if self.cleaned_data.get("clear_payment_secrets"):
            instance.razorpay_secret_encrypted = ""
            instance.razorpay_webhook_secret_encrypted = ""
            instance.stripe_secret_encrypted = ""
            instance.stripe_webhook_secret_encrypted = ""
        for field, setter in (("razorpay_secret", instance.set_razorpay_secret), ("razorpay_webhook_secret", instance.set_razorpay_webhook_secret), ("stripe_secret", instance.set_stripe_secret), ("stripe_webhook_secret", instance.set_stripe_webhook_secret)):
            if self.cleaned_data.get(field):
                setter(self.cleaned_data[field].strip())
        if commit:
            instance.save()
        return instance
