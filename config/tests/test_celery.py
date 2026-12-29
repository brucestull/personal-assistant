# config/tests/test_celery.py

from unittest import TestCase

from kombu import Connection
from kombu.exceptions import VersionMismatch


class CeleryRedisTests(TestCase):
    def test_installed_redis_library_works_with_celery(self):
        """
        Kombu (part of Celery) refuses to start with a `redis` that is too old.

        It checks that when it opens a connection. Nothing listens on port 1, so
        "can't connect" is the good answer here, and "wrong version" is the bad one.
        """
        connection = Connection("redis://127.0.0.1:1/0")

        with self.assertRaises(connection.connection_errors) as caught:
            connection.channel()

        self.assertNotIsInstance(caught.exception, VersionMismatch)
