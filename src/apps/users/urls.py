from django.urls import path
from apps.users import views

urlpatterns = [
    path("register/", views.RegisterView.as_view()),
    path("login/", views.LoginView.as_view()),
    path("logout/", views.LogoutView.as_view()),
    path("me/", views.MeView.as_view()),
    path("password-reset/", views.ResetRequestView.as_view()),
    path("password-reset/confirm/", views.ResetConfirmView.as_view()),
]
