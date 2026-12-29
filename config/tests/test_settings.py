# config/tests/test_settings.py

import os
import runpy
from unittest import TestCase, mock

from django.conf import settings

SETTINGS_FILE = settings.BASE_DIR / "config" / "settings.py"
HEROKU_HOSTS = [
    "flynnt-knapp-8e0b83ab9b88.herokuapp.com",
    "dev.quarterdeck.flynntknapp.com",
]


def load_settings(**environment):
    """
    Run `config/settings.py` with only these environment variables.

    The settings of the running tests stay as they are, and a local `.env` file
    isn't read.
    """
    with (
        mock.patch.dict(os.environ, environment, clear=True),
        mock.patch("dotenv.load_dotenv"),
    ):
        return runpy.run_path(str(SETTINGS_FILE))


def load_production_settings(**environment):
    return load_settings(
        ENVIRONMENT="production",
        SECRET_KEY="only-for-this-test",
        DATABASE_URL="postgres://user:password@db:5432/name",
        **environment,
    )


class ProductionSettingsTests(TestCase):
    def test_defaults_keep_heroku_working(self):
        production = load_production_settings(REDISCLOUD_URL="redis://heroku:1/0")

        self.assertFalse(production["DEBUG"])
        self.assertEqual(production["ALLOWED_HOSTS"], HEROKU_HOSTS)
        self.assertEqual(production["CSRF_TRUSTED_ORIGINS"], [])
        self.assertEqual(production["CELERY_BROKER_URL"], "redis://heroku:1/0")
        self.assertEqual(production["CELERY_RESULT_BACKEND"], "redis://heroku:1/0")

    def test_hosts_and_origins_come_from_the_environment(self):
        production = load_production_settings(
            ALLOWED_HOSTS="one.pit, two.pit,",
            CSRF_TRUSTED_ORIGINS="https://one.pit",
        )

        self.assertEqual(production["ALLOWED_HOSTS"], ["one.pit", "two.pit"])
        self.assertEqual(production["CSRF_TRUSTED_ORIGINS"], ["https://one.pit"])

    def test_empty_host_variable_uses_the_defaults(self):
        production = load_production_settings(ALLOWED_HOSTS="")

        self.assertEqual(production["ALLOWED_HOSTS"], HEROKU_HOSTS)

    def test_https_behind_a_proxy(self):
        production = load_production_settings()

        self.assertEqual(
            production["SECURE_PROXY_SSL_HEADER"],
            ("HTTP_X_FORWARDED_PROTO", "https"),
        )
        self.assertTrue(production["SESSION_COOKIE_SECURE"])
        self.assertTrue(production["CSRF_COOKIE_SECURE"])

    def test_whitenoise_comes_right_after_security(self):
        self.assertEqual(
            load_production_settings()["MIDDLEWARE"][:2],
            [
                "django.middleware.security.SecurityMiddleware",
                "whitenoise.middleware.WhiteNoiseMiddleware",
            ],
        )


class OtherSettingsTests(TestCase):
    def test_redis_url_wins_over_the_heroku_name(self):
        loaded = load_settings(
            REDIS_URL="redis://home:6379/0", REDISCLOUD_URL="redis://heroku:1/0"
        )

        self.assertEqual(loaded["CELERY_BROKER_URL"], "redis://home:6379/0")
        self.assertEqual(loaded["CELERY_RESULT_BACKEND"], "redis://home:6379/0")

    def test_redis_defaults_to_this_computer(self):
        self.assertEqual(
            load_settings()["CELERY_BROKER_URL"], "redis://localhost:6379/0"
        )

    def test_development_does_not_need_https(self):
        development = load_settings()

        self.assertTrue(development["DEBUG"])
        self.assertNotIn("SECURE_PROXY_SSL_HEADER", development)
        self.assertNotIn("SESSION_COOKIE_SECURE", development)
