from core.settings.base import *  # noqa: F403
from core.settings._env import config, csv

DEBUG = config("DEBUG", default=True, cast=bool)
ALLOWED_HOSTS = csv("ALLOWED_HOSTS", "localhost,127.0.0.1")
