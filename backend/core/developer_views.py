from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
import logging
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods
from .emails import send_momento_mail
from .forms import DeveloperSettingsForm
from .models import DeveloperSettings


def _is_developer(user):
    return user.is_authenticated and user.is_active and user.is_superuser


@user_passes_test(_is_developer, login_url="/admin/login/")
@require_http_methods(["GET", "POST"])
def developer_settings(request):
    configuration = DeveloperSettings.current()
    if request.method == "POST":
        form = DeveloperSettingsForm(request.POST, instance=configuration)
        if form.is_valid():
            configuration = form.save(commit=False)
            configuration.updated_by = request.user
            configuration.save()
            form.instance = configuration
            if request.POST.get("action") == "test_email":
                recipient = form.cleaned_data.get("test_email")
                if not recipient:
                    messages.error(request, "Enter an address to receive the test email.")
                else:
                    try:
                        send_momento_mail("Momento email delivery test", "Your Momento email settings are working.", [recipient], force_smtp=True)
                        messages.success(request, f"Test email sent to {recipient}.")
                    except Exception:
                        logging.getLogger(__name__).exception("Momento SMTP test failed")
                        messages.error(request, "Email test failed. Check the Gmail account and App Password, then try again.")
            else:
                messages.success(request, "Developer settings saved.")
            return redirect("developer-settings")
        messages.error(request, "Please correct the highlighted settings.")
    else:
        form = DeveloperSettingsForm(instance=configuration)
    return render(request, "core/developer_settings.html", {
        "form": form,
        "configuration": configuration,
        "email_ready": bool(configuration.email_enabled and configuration.smtp_host and configuration.smtp_username and configuration.has_smtp_password),
        "mobile_site_url": f"http://{settings.MOMENTO_LAN_HOST}:5500/" if settings.MOMENTO_LAN_HOST else "",
    })
