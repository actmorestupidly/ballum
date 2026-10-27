from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from apps.users.models import User


@admin.register(User)
class BallumUserAdmin(UserAdmin):
    ordering = ["email"]
    list_display = ["email", "first_name", "is_staff", "is_active"]
    search_fields = ["email", "first_name", "last_name"]
    fieldsets = ((None, {"fields": ("email", "password")}),
                 ("Профиль", {"fields": ("first_name", "last_name", "timezone")}),
                 ("Доступ", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
                 ("Даты", {"fields": ("last_login", "date_joined")}))
    add_fieldsets = ((None, {"classes": ("wide",), "fields": ("email", "password1", "password2")}),)
