from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import ContactMessage, NewsletterSubscriber, Order, StoryEntry, UserProfile

User = get_user_model()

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
    list_display = ("id", "customer_email", "total_amount", "status", "payment_status", "created_at")
    list_filter = ("status", "payment_status", "created_at")
    search_fields = ("customer_email", "promo_code")
    readonly_fields = ("created_at",)
