"""Tests for the app_tracker REST API (DefaultRouter at <mount>/api/)."""

import base64

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from app_tracker.models import (
    URL,
    Application,
    DjangoModel,
    Host,
    Label,
    LanguageFrameworkSystem,
    Note,
    OperatingSystem,
    OrganizationalConcept,
    Project,
    Ram,
    SSHConnection,
)

CustomUser = get_user_model()

BASENAMES = [
    "api-application",
    "api-project",
    "api-host",
    "api-ssh-connection",
    "api-operating-system",
    "api-ram",
    "api-lfs",
    "api-organizational-concept",
    "api-label",
    "api-note",
    "api-url",
    "api-django-model",
]


def list_url(basename):
    return reverse(f"app_tracker:{basename}-list")


def detail_url(basename, pk):
    return reverse(f"app_tracker:{basename}-detail", kwargs={"pk": pk})


class APITestBase(TestCase):
    def setUp(self):
        self.user = CustomUser.objects.create_user(
            username="api", password="pass", registration_accepted=True
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.lfs = LanguageFrameworkSystem.objects.create(name="Python")
        self.app = Application.objects.create(name="App One")
        self.app.language_framework_systems.add(self.lfs)


class APIRootTest(APITestBase):
    def test_root_lists_every_endpoint(self):
        resp = self.client.get(reverse("app_tracker:api-root"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(
            set(resp.data),
            {
                "applications",
                "projects",
                "hosts",
                "ssh-connections",
                "operating-systems",
                "rams",
                "language-framework-systems",
                "organizational-concepts",
                "labels",
                "notes",
                "urls",
                "django-models",
            },
        )

    def test_root_is_mounted_under_api(self):
        self.assertEqual(reverse("app_tracker:api-root"), "/app-tracker/api/")

    def test_every_list_endpoint_returns_200(self):
        for basename in BASENAMES:
            with self.subTest(basename=basename):
                self.assertEqual(self.client.get(list_url(basename)).status_code, 200)


class APIPermissionTest(TestCase):
    def setUp(self):
        self.client = APIClient()
        CustomUser.objects.create_user(
            username="nope", password="pass", registration_accepted=False
        )
        CustomUser.objects.create_user(
            username="yes", password="pass", registration_accepted=True
        )

    def test_anonymous_denied_everywhere(self):
        for basename in BASENAMES:
            with self.subTest(basename=basename):
                self.assertIn(
                    self.client.get(list_url(basename)).status_code, (401, 403)
                )

    def test_unaccepted_user_denied(self):
        self.client.login(username="nope", password="pass")
        self.assertEqual(self.client.get(list_url("api-application")).status_code, 403)

    def test_basic_auth(self):
        token = base64.b64encode(b"yes:pass").decode()
        self.client.credentials(HTTP_AUTHORIZATION=f"Basic {token}")
        self.assertEqual(self.client.get(list_url("api-host")).status_code, 200)


class APICrudTest(APITestBase):
    """Create, retrieve, patch and delete through every endpoint."""

    def _crud(self, basename, model, create_data, patch_data):
        resp = self.client.post(list_url(basename), create_data, format="json")
        self.assertEqual(resp.status_code, 201, resp.data)
        pk = resp.data["id"]
        self.assertTrue(model.objects.filter(pk=pk).exists())

        resp = self.client.get(detail_url(basename, pk))
        self.assertEqual(resp.status_code, 200)

        resp = self.client.patch(detail_url(basename, pk), patch_data, format="json")
        self.assertEqual(resp.status_code, 200, resp.data)
        for key, value in patch_data.items():
            self.assertEqual(resp.data[key], value)

        resp = self.client.delete(detail_url(basename, pk))
        self.assertEqual(resp.status_code, 204)
        self.assertFalse(model.objects.filter(pk=pk).exists())

    def test_application(self):
        self._crud(
            "api-application",
            Application,
            {"name": "New App", "language_framework_systems": [self.lfs.pk]},
            {"is_favorite": True, "testing_level": "high"},
        )

    def test_project(self):
        self._crud("api-project", Project, {"name": "Proj"}, {"description": "Updated"})

    def test_host(self):
        self._crud(
            "api-host",
            Host,
            {"name": "pi-01", "host_name": "pi-01", "ip_address": "10.0.0.5"},
            {"status": "PAUSED"},
        )

    def test_ssh_connection(self):
        a = Host.objects.create(name="a", host_name="a")
        b = Host.objects.create(name="b", host_name="b")
        self._crud(
            "api-ssh-connection",
            SSHConnection,
            {"client": a.pk, "server": b.pk},
            {"passphrase_protected": True},
        )

    def test_operating_system(self):
        self._crud(
            "api-operating-system",
            OperatingSystem,
            {"name": "Ubuntu 24.04"},
            {"code_name": "Noble Numbat"},
        )

    def test_ram(self):
        self._crud("api-ram", Ram, {"name": "8GB"}, {"name": "16GB"})

    def test_language_framework_system(self):
        self._crud("api-lfs", LanguageFrameworkSystem, {"name": "Go"}, {"name": "Rust"})

    def test_organizational_concept(self):
        self._crud(
            "api-organizational-concept",
            OrganizationalConcept,
            {"name": "Naming", "applications": [self.app.pk]},
            {"description": "How repos are named"},
        )

    def test_label(self):
        self._crud(
            "api-label",
            Label,
            {"name": "bug", "application": [self.app.pk]},
            {"hue": "#FF0000"},
        )

    def test_note(self):
        self._crud(
            "api-note",
            Note,
            {"title": "T", "content": "C", "application": self.app.pk},
            {"title": "T2"},
        )

    def test_url(self):
        self._crud(
            "api-url",
            URL,
            {"label": "Docs", "url": "https://example.com", "application": self.app.pk},
            {"url_type": "documentation"},
        )

    def test_django_model(self):
        self._crud(
            "api-django-model",
            DjangoModel,
            {"name": "Widget", "description": "A widget", "application": self.app.pk},
            {"is_current_model": True},
        )


class APIBehaviourTest(APITestBase):
    def test_project_owner_defaults_to_request_user(self):
        resp = self.client.post(list_url("api-project"), {"name": "P"}, format="json")
        self.assertEqual(resp.data["owner"], [self.user.pk])

    def test_project_applications_are_writable(self):
        resp = self.client.post(
            list_url("api-project"),
            {"name": "P", "applications": [self.app.pk]},
            format="json",
        )
        project = Project.objects.get(pk=resp.data["id"])
        self.assertEqual(list(project.applications.all()), [self.app])

        other = Application.objects.create(name="Two")
        self.client.patch(
            detail_url("api-project", project.pk),
            {"applications": [other.pk]},
            format="json",
        )
        self.assertEqual(list(project.applications.all()), [other])

    def test_project_patch_without_applications_leaves_them(self):
        project = Project.objects.create(name="P")
        self.app.project.add(project)
        self.client.patch(
            detail_url("api-project", project.pk), {"description": "x"}, format="json"
        )
        self.assertEqual(list(project.applications.all()), [self.app])

    def test_application_exposes_read_only_reverse_relations(self):
        host = Host.objects.create(name="h", host_name="h")
        host.applications.add(self.app)
        note = Note.objects.create(title="n", content="c", application=self.app)
        resp = self.client.get(detail_url("api-application", self.app.pk))
        self.assertEqual(resp.data["hosts"], [host.pk])
        self.assertEqual(resp.data["notes"], [note.pk])
        # Writing a read-only field is ignored.
        self.client.patch(
            detail_url("api-application", self.app.pk), {"hosts": []}, format="json"
        )
        self.assertEqual(list(self.app.hosts.all()), [host])

    def test_application_requires_language_framework_systems(self):
        resp = self.client.post(list_url("api-application"), {"name": "X"})
        self.assertEqual(resp.status_code, 400)
        self.assertIn("language_framework_systems", resp.data)

    def test_read_only_timestamps(self):
        resp = self.client.post(
            list_url("api-ram"),
            {"name": "2GB", "created": "2000-01-01T00:00:00Z"},
            format="json",
        )
        self.assertNotEqual(resp.data["created"][:4], "2000")

    def test_host_status_filter(self):
        Host.objects.create(name="a", host_name="a", status="ACTIVE")
        Host.objects.create(name="r", host_name="r", status="RETIRED")
        resp = self.client.get(list_url("api-host"), {"status": "retired"})
        self.assertEqual([h["name"] for h in resp.data], ["r"])

    def test_host_includes_display_names(self):
        os_ = OperatingSystem.objects.create(name="Debian 12")
        Host.objects.create(name="a", host_name="a", operating_system=os_)
        resp = self.client.get(list_url("api-host"))
        self.assertEqual(resp.data[0]["operating_system_name"], "Debian 12")
        self.assertIsNone(resp.data[0]["ram_name"])

    def test_ssh_connection_names(self):
        a = Host.objects.create(name="a", host_name="a", ip_address="10.0.0.1")
        b = Host.objects.create(name="b", host_name="b")
        SSHConnection.objects.create(client=a, server=b)
        resp = self.client.get(list_url("api-ssh-connection"))
        self.assertEqual(resp.data[0]["client_name"], "a (10.0.0.1)")
        self.assertEqual(resp.data[0]["server_name"], "b (no IP)")

    def test_browsable_api_renders(self):
        self.client.force_authenticate(None)
        self.client.login(username="api", password="pass")
        resp = self.client.get(list_url("api-host"), HTTP_ACCEPT="text/html")
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Host List")
