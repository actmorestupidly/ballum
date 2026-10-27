from django.urls import path
from apps.dashboard import views

app_name = "dashboard"
urlpatterns = [
    path("", views.dashboard, name="overview"),
    path("disciplines/", views.dashboard, {"page": "disciplines"}, name="disciplines"),
    path("disciplines/<uuid:discipline_id>/", views.dashboard, {"page": "detail"}, name="detail"),
    path("assignments/", views.dashboard, {"page": "assignments"}, name="assignments"),
    path("grades/", views.dashboard, {"page": "grades"}, name="grades"),
    path("attendance/", views.dashboard, {"page": "attendance"}, name="attendance"),
    path("profile/", views.dashboard, {"page": "profile"}, name="profile"),
    path("login/", views.auth_page, name="login"),
    path("register/", views.auth_page, {"mode": "register"}, name="register"),
    path("forgot-password/", views.auth_page, {"mode": "forgot"}, name="forgot"),
    path("reset-password/<str:uid>/<str:token>/", views.auth_page, {"mode": "reset"}, name="reset"),
]
