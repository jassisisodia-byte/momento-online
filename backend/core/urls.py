from django.urls import path
from . import views

urlpatterns = [

    path("contact/", views.contact, name="contact"),
    path("newsletter/", views.newsletter, name="newsletter"),
    path("auth/register/", views.register, name="register"),
    path("auth/login/", views.login, name="login"),
    path("auth/logout/", views.logout, name="logout"),
    path("auth/profile/", views.user_profile, name="profile"),
    path("auth/profile/avatar/", views.profile_avatar, name="profile-avatar"),
    path("auth/verify-email/", views.verify_email, name="verify-email"),
    path("auth/verify-email/resend/", views.resend_verification, name="resend-verification"),
    path("auth/password-reset/", views.password_reset_request, name="password-reset"),
    path("auth/password-reset/confirm/", views.password_reset_confirm, name="password-reset-confirm"),
    path("auth/data-export/", views.export_account_data, name="data-export"),
    path("auth/account/", views.delete_account, name="delete-account"),
    path("stories/", views.StoryListCreateView.as_view(), name="stories"),
    path("stories/<int:pk>/media/<str:kind>/", views.story_media, name="story-media"),
    path("stories/<int:pk>/", views.StoryDetailView.as_view(), name="story-detail"),
    path("orders/", views.OrderListView.as_view(), name="orders-list"),
    path("orders/create/", views.create_order, name="orders-create"),
 ]
