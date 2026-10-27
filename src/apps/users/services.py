import logging
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.db import IntegrityError, transaction
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode

from apps.users.models import User


@transaction.atomic
def register(*, email, password, first_name):
    from apps.academics.models import StudyProfile

    email = email.strip().lower()
    candidate = User(email=email, first_name=first_name)
    validate_password(password, user=candidate)
    try:
        with transaction.atomic():
            user = User.objects.create_user(email=email, password=password, first_name=first_name)
    except IntegrityError as exc:
        raise ValidationError({"email": "Этот email уже используется."}) from exc
    StudyProfile.objects.create(user=user)
    return user


@transaction.atomic
def update_profile(*, user, changes):
    from apps.academics.models import StudyProfile

    if "timezone" in changes:
        try:
            ZoneInfo(changes["timezone"])
        except (ZoneInfoNotFoundError, ValueError) as exc:
            raise ValidationError({"timezone": "Неизвестный часовой пояс."}) from exc
    for field in ("first_name", "last_name", "timezone"):
        if field in changes:
            setattr(user, field, changes[field])
    user.full_clean(exclude=["password"])
    user.save(update_fields=["first_name", "last_name", "timezone"])
    profile, _ = StudyProfile.objects.get_or_create(user=user)
    for field in ("group_name", "course"):
        if field in changes:
            setattr(profile, field, changes[field])
    profile.full_clean()
    profile.save()
    return user


def send_password_reset(*, email):
    user = User.objects.filter(email__iexact=email.strip(), is_active=True).first()
    if user is None or not user.has_usable_password():
        return
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    url = f"{settings.PUBLIC_BASE_URL}/reset-password/{uid}/{token}/"
    try:
        send_mail("Восстановление доступа к Ballum", f"Чтобы задать новый пароль, откройте ссылку:\n{url}\n\nСсылка действует один час. Если вы не запрашивали сброс, проигнорируйте письмо.", settings.DEFAULT_FROM_EMAIL, [user.email])
    except Exception:
        logging.getLogger(__name__).exception("Password reset email could not be sent")


def reset_password(*, uid, token, password):
    try:
        user = User.objects.get(pk=force_str(urlsafe_base64_decode(uid)), is_active=True)
    except (ValueError, TypeError, OverflowError, UnicodeDecodeError, ValidationError, User.DoesNotExist) as exc:
        raise ValidationError({"token": "Ссылка недействительна или устарела."}) from exc
    if not default_token_generator.check_token(user, token):
        raise ValidationError({"token": "Ссылка недействительна или устарела."})
    validate_password(password, user=user)
    user.set_password(password)
    user.save(update_fields=["password"])
