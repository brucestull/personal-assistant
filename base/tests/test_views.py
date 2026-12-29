# base/tests/test_views.py

from django.test import TestCase, override_settings


class HealthCheckTests(TestCase):
    def test_says_ok_without_login_or_database(self):
        with self.assertNumQueries(0):
            response = self.client.get("/health-check/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")
        self.assertEqual(response["Content-Type"], "text/plain")

    @override_settings(MAINTENANCE_MODE=True)
    def test_works_in_maintenance_mode(self):
        self.assertEqual(self.client.get("/health-check/").status_code, 200)
        self.assertEqual(self.client.get("/").status_code, 503)
