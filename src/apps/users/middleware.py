from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.utils import timezone


class UserTimezoneMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            if request.user.is_authenticated:
                try:
                    timezone.activate(ZoneInfo(request.user.timezone))
                except (ZoneInfoNotFoundError, ValueError):
                    timezone.activate(timezone.get_default_timezone())
            return self.get_response(request)
        finally:
            timezone.deactivate()
