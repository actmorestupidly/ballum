from django.contrib import admin
from django.urls import include, path
from apps.dashboard.views import OverviewAPI
from core.health import live, ready

urlpatterns = [
    path("admin/", admin.site.urls),
    path("health/live/", live), path("health/ready/", ready),
    path("api/auth/", include("apps.users.urls")),
    path("api/", include("apps.academics.urls")),
    path("api/", include("apps.assignments.urls")),
    path("api/", include("apps.grades.urls")),
    path("api/", include("apps.attendance.urls")),
    path("api/dashboard/", OverviewAPI.as_view()),
    path("", include("apps.dashboard.urls")),
]
