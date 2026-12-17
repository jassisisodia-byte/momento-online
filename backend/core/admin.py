from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import ContactMessage, NewsletterSubscriber, Order, StoryEntry, UserProfile, PaymentAttempt, Product

User = get_user_model()
admin.site.site_header = "Momento Studio administration"
admin.site.site_title = "Momento Admin"
admin.site.index_title = "Store and customer workspace"

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    extra = 0
    readonly_fields = ("updated_at", "email_verified_at")
    fieldsets = (("Contact details", {"fields": ("phone_number",)}), ("Address", {"fields": ("address_line_1", "address_line_2", "city", "state_region", "postal_code", "country")}), ("Profile image", {"fields": ("avatar",)}), ("Account security", {"fields": ("email_verified_at", "email_verification_required")}), ("Activity", {"fields": ("updated_at",)}))

try:
    admin.site.unregister(User)
except admin.sites.NotRegistered:
    pass

@admin.register(User)
class MomentoUserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    list_display = ("email", "first_name", "last_name", "is_staff", "is_active", "date_joined")
    list_display_links = ("email",)
    search_fields = ("email", "first_name", "last_name")
    ordering = ("-date_joined",)
    readonly_fields = ("last_login", "date_joined")

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "topic", "created_at")
    search_fields = ("name", "email", "message")
    readonly_fields = ("created_at",)

@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ("email", "subscribed_at")
    search_fields = ("email",)

@admin.register(StoryEntry)
class StoryEntryAdmin(admin.ModelAdmin):
    list_display = ("prompt_title", "user", "qr_slug", "created_at")
    search_fields = ("prompt_title", "transcript", "user__email", "qr_slug")
    readonly_fields = ("created_at",)

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "customer_email", "recipient_name", "recipient_email", "total_amount", "currency", "status", "payment_status", "created_at")
    list_filter = ("status", "payment_status", "created_at")
    search_fields = ("customer_email", "promo_code", "shipping_address__recipient__email", "shipping_address__recipient__first_name", "shipping_address__recipient__last_name")
    readonly_fields = ("created_at",)

    @admin.display(description="Recipient")
    def recipient_name(self, order):
        recipient = order.shipping_address.get("recipient", {}) if isinstance(order.shipping_address, dict) else {}
        return " ".join(filter(None, (recipient.get("first_name", ""), recipient.get("last_name", "")))) or "-"

    @admin.display(description="Recipient email")
    def recipient_email(self, order):
        recipient = order.shipping_address.get("recipient", {}) if isinstance(order.shipping_address, dict) else {}
        return recipient.get("email", "") or "-"

@admin.register(PaymentAttempt)
class PaymentAttemptAdmin(admin.ModelAdmin):
    list_display = ("id", "order", "provider", "provider_order_id", "provider_payment_id", "status", "amount_minor", "currency", "created_at")
    list_filter = ("provider", "status", "currency", "created_at")
    search_fields = ("provider_order_id", "provider_payment_id", "order__customer_email")
    readonly_fields = ("created_at", "updated_at")

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "is_active", "is_featured", "sort_order", "updated_at")
    list_filter = ("category", "is_active", "is_featured")
    search_fields = ("name", "description", "slug")
    list_editable = ("price", "is_active", "is_featured", "sort_order")
    prepopulated_fields = {"slug": ("name",)}
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (("Product details", {"fields": ("name", "slug", "category", "description", "image_url")}), ("Pricing and visibility", {"fields": ("price", "is_active", "is_featured", "sort_order")}), ("Activity", {"fields": ("created_at", "updated_at")}))
    actions = ("activate_products", "deactivate_products")

    @admin.action(description="Show selected products on the storefront")
    def activate_products(self, request, queryset): queryset.update(is_active=True)

    @admin.action(description="Hide selected products from new orders")
    def deactivate_products(self, request, queryset): queryset.update(is_active=False)
