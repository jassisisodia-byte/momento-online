from django import forms
from .models import DeveloperSettings


class DeveloperSettingsForm(forms.ModelForm):
    smtp_app_password = forms.CharField(required=False, strip=False, widget=forms.PasswordInput(render_value=False, attrs={"autocomplete": "new-password"}), label="Gmail App Password")
    clear_smtp_password = forms.BooleanField(required=False, label="Remove saved app password")
    test_email = forms.EmailField(required=False, label="Send test email to")

    class Meta:
        model = DeveloperSettings
        fields = ("company_name", "company_domain", "support_email", "outbound_email", "from_name", "email_enabled", "email_provider", "smtp_host", "smtp_port", "smtp_username", "smtp_use_tls", "smtp_use_ssl")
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
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.cleaned_data.get("clear_smtp_password"):
            instance.smtp_password_encrypted = ""
        if self.cleaned_data.get("smtp_app_password"):
            app_password = self.cleaned_data["smtp_app_password"].replace(" ", "").strip()
            instance.set_smtp_password(app_password)
        if commit:
            instance.save()
        return instance
