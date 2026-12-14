# Initial models for the Momento API.
import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    initial = True
    dependencies = [migrations.swappable_dependency(settings.AUTH_USER_MODEL)]
    operations = [
        migrations.CreateModel(name="ContactMessage", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("name", models.CharField(max_length=150)), ("email", models.EmailField(max_length=254)), ("topic", models.CharField(max_length=200)), ("message", models.TextField()), ("created_at", models.DateTimeField(auto_now_add=True))]),
        migrations.CreateModel(name="NewsletterSubscriber", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("email", models.EmailField(max_length=254, unique=True)), ("subscribed_at", models.DateTimeField(auto_now_add=True))]),
        migrations.CreateModel(name="Order", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("customer_email", models.EmailField(max_length=254)), ("items_json", models.JSONField(default=list)), ("total_amount", models.DecimalField(decimal_places=2, max_digits=10)), ("promo_code", models.CharField(blank=True, max_length=80)), ("status", models.CharField(default="pending", max_length=30)), ("created_at", models.DateTimeField(auto_now_add=True)), ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="orders", to=settings.AUTH_USER_MODEL))]),
        migrations.CreateModel(name="StoryEntry", fields=[("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")), ("prompt_title", models.CharField(max_length=255)), ("transcript", models.TextField()), ("audio_file", models.FileField(blank=True, null=True, upload_to="stories/audio/")), ("photo", models.ImageField(blank=True, null=True, upload_to="stories/photos/")), ("qr_slug", models.SlugField(default=uuid.uuid4, max_length=100, unique=True)), ("created_at", models.DateTimeField(auto_now_add=True)), ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="stories", to=settings.AUTH_USER_MODEL))]),
    ]
