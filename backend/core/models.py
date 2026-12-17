import uuid
from django.conf import settings
from django.db import models

class ContactMessage(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    topic = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} | {self.topic}"

class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email

class StoryEntry(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="stories")
    prompt_title = models.CharField(max_length=255)
    transcript = models.TextField()
    audio_file = models.FileField(upload_to="stories/audio/", blank=True, null=True)
    photo = models.ImageField(upload_to="stories/photos/", blank=True, null=True)
    qr_slug = models.SlugField(max_length=100, unique=True, default=uuid.uuid4)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.prompt_title} ({self.user})"

class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", "Pending payment"
        PROCESSING = "processing", "Processing"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, blank=True, null=True, related_name="orders")
    customer_email = models.EmailField()
    items_json = models.JSONField(default=list)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="INR")
    promo_code = models.CharField(max_length=80, blank=True)
    shipping_address = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.PENDING)
    payment_status = models.CharField(max_length=30, default="not_configured")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Order #{self.pk} | {self.customer_email}"


class Product(models.Model):
    class Category(models.TextChoices):
        LIFE_STORY = "life_story", "Life Story Books"
        BABY_BOOK = "baby_book", "Baby Books"
        ORNAMENT = "ornament", "Ornaments"
        EXTRA = "extra", "Extras and services"
        SERVICE = "service", "Services"

    name = models.CharField(max_length=180, unique=True)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.LIFE_STORY, db_index=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image_url = models.URLField(max_length=1000, blank=True, help_text="Use a publicly accessible image URL; GitHub Pages remains static.")
    is_active = models.BooleanField(default=True, db_index=True)
    is_featured = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("category", "sort_order", "name")
        indexes = [models.Index(fields=("category", "is_active", "sort_order"), name="core_product_catalog_idx")]

    def save(self, *args, **kwargs):
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)[:200]
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    phone_number = models.CharField(max_length=32, blank=True)
    address_line_1 = models.CharField(max_length=255, blank=True)
    address_line_2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=120, blank=True)
    state_region = models.CharField(max_length=120, blank=True)
    postal_code = models.CharField(max_length=24, blank=True)
    country = models.CharField(max_length=120, blank=True)
    avatar = models.ImageField(upload_to="profiles/", blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)
    email_verified_at = models.DateTimeField(blank=True, null=True)
    email_verification_required = models.BooleanField(default=False)

    def __str__(self):
        return f"Profile: {self.user.get_full_name() or self.user.email}"


class DeveloperSettings(models.Model):
    class EmailProvider(models.TextChoices):
        GMAIL = "gmail", "Gmail SMTP"
        CUSTOM = "custom", "Custom SMTP"

    company_name = models.CharField(max_length=120, default="Momento")
    company_domain = models.CharField(max_length=253, blank=True, help_text="Company website or email domain, for display and future settings.")
    support_email = models.EmailField(blank=True)
    outbound_email = models.EmailField(blank=True, help_text="Gmail address to use as the verified sender.")
    from_name = models.CharField(max_length=120, default="Momento")
    email_enabled = models.BooleanField(default=False)
    email_provider = models.CharField(max_length=20, choices=EmailProvider.choices, default=EmailProvider.GMAIL)
    smtp_host = models.CharField(max_length=255, blank=True)
    smtp_port = models.PositiveSmallIntegerField(default=587)
    smtp_username = models.CharField(max_length=254, blank=True)
    smtp_password_encrypted = models.TextField(blank=True, editable=False)
    smtp_use_tls = models.BooleanField(default=True)
    smtp_use_ssl = models.BooleanField(default=False)
    store_currency = models.CharField(max_length=3, default="INR", choices=(("INR", "Indian Rupee (INR)"), ("USD", "US Dollar (USD)"), ("GBP", "British Pound (GBP)"), ("EUR", "Euro (EUR)")))
    payment_mode = models.CharField(max_length=10, default="test", choices=(("test", "Test mode"), ("live", "Live mode")))
    default_gateway = models.CharField(max_length=10, default="razorpay", choices=(("razorpay", "Razorpay"), ("stripe", "Stripe")))
    razorpay_enabled = models.BooleanField(default=False)
    razorpay_key_id = models.CharField(max_length=160, blank=True)
    razorpay_secret_encrypted = models.TextField(blank=True, editable=False)
    razorpay_webhook_secret_encrypted = models.TextField(blank=True, editable=False)
    stripe_enabled = models.BooleanField(default=False)
    stripe_publishable_key = models.CharField(max_length=160, blank=True)
    stripe_secret_encrypted = models.TextField(blank=True, editable=False)
    stripe_webhook_secret_encrypted = models.TextField(blank=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="developer_setting_updates")

    class Meta:
        verbose_name = "Developer settings"
        verbose_name_plural = "Developer settings"

    def __str__(self):
        return "Momento developer settings"

    @classmethod
    def current(cls):
        instance, _ = cls.objects.get_or_create(pk=1)
        return instance

    @property
    def has_smtp_password(self):
        return bool(self.smtp_password_encrypted)

    def set_smtp_password(self, raw_password):
        if raw_password:
            from cryptography.fernet import Fernet
            cipher = Fernet(settings.MOMENTO_CREDENTIALS_KEY.encode("ascii"))
            self.smtp_password_encrypted = cipher.encrypt(raw_password.encode("utf-8")).decode("ascii")

    def get_smtp_password(self):
        if not self.smtp_password_encrypted:
            return ""
        from cryptography.fernet import Fernet
        cipher = Fernet(settings.MOMENTO_CREDENTIALS_KEY.encode("ascii"))
        return cipher.decrypt(self.smtp_password_encrypted.encode("ascii")).decode("utf-8")

    def _set_secret(self, field, raw_value):
        if raw_value:
            from cryptography.fernet import Fernet
            cipher = Fernet(settings.MOMENTO_CREDENTIALS_KEY.encode("ascii"))
            setattr(self, field, cipher.encrypt(raw_value.encode("utf-8")).decode("ascii"))

    def _get_secret(self, field):
        value = getattr(self, field)
        if not value:
            return ""
        from cryptography.fernet import Fernet
        cipher = Fernet(settings.MOMENTO_CREDENTIALS_KEY.encode("ascii"))
        return cipher.decrypt(value.encode("ascii")).decode("utf-8")

    def set_razorpay_secret(self, value): self._set_secret("razorpay_secret_encrypted", value)
    def get_razorpay_secret(self): return self._get_secret("razorpay_secret_encrypted")
    def set_razorpay_webhook_secret(self, value): self._set_secret("razorpay_webhook_secret_encrypted", value)
    def get_razorpay_webhook_secret(self): return self._get_secret("razorpay_webhook_secret_encrypted")
    def set_stripe_secret(self, value): self._set_secret("stripe_secret_encrypted", value)
    def get_stripe_secret(self): return self._get_secret("stripe_secret_encrypted")
    def set_stripe_webhook_secret(self, value): self._set_secret("stripe_webhook_secret_encrypted", value)
    def get_stripe_webhook_secret(self): return self._get_secret("stripe_webhook_secret_encrypted")


class PaymentAttempt(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="payment_attempts")
    provider = models.CharField(max_length=12, choices=(("razorpay", "Razorpay"), ("stripe", "Stripe")))
    provider_order_id = models.CharField(max_length=255, blank=True, db_index=True)
    provider_payment_id = models.CharField(max_length=255, blank=True, db_index=True)
    status = models.CharField(max_length=24, default="created")
    amount_minor = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self): return f"{self.provider} payment for order #{self.order_id} ({self.status})"
