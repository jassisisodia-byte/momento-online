from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.contrib.admin.views.decorators import staff_member_required
from django.views.static import serve
from django.urls import include, path
from core.views import api_index, service_home
from core.developer_views import developer_settings

urlpatterns = [
    path("", service_home, name="home"),
    path("admin/", admin.site.urls),
    path("developer/", developer_settings, name="developer-settings"),
    path("api/", api_index, name="api-index"),
    path("api/", include("core.urls")),
]

if settings.DEBUG:
    urlpatterns += [path("admin-media/<path:path>", staff_member_required(serve), {"document_root": settings.MEDIA_ROOT})]
