# app_tracker/api/views.py
"""
REST API for app_tracker (DRF DefaultRouter, mounted at /app-tracker/api/).

Endpoints, serializers and field names match the standalone dj-app-tracker
package, so the same API clients work against this site and toolkit.
"""

from rest_framework import permissions, viewsets

from app_tracker import models
from app_tracker.api import serializers
from base.permissions import RegistrationAcceptedPermission


class AppTrackerViewSet(viewsets.ModelViewSet):
    permission_classes = [permissions.IsAuthenticated, RegistrationAcceptedPermission]


class ApplicationViewSet(AppTrackerViewSet):
    serializer_class = serializers.ApplicationSerializer
    queryset = models.Application.objects.prefetch_related(
        "project", "language_framework_systems", "hosts", "notes", "urls"
    ).order_by("name")


class ProjectViewSet(AppTrackerViewSet):
    serializer_class = serializers.ProjectSerializer
    queryset = models.Project.objects.prefetch_related(
        "owner", "applications"
    ).order_by("name")


class HostViewSet(AppTrackerViewSet):
    serializer_class = serializers.HostSerializer
    queryset = models.Host.objects.select_related(
        "operating_system", "ram"
    ).prefetch_related("applications")

    def get_queryset(self):
        """Optional `?status=ACTIVE|PAUSED|RETIRED` filter."""
        qs = super().get_queryset()
        status = self.request.query_params.get("status")
        if status:
            qs = qs.filter(status=status.upper())
        return qs


class SSHConnectionViewSet(AppTrackerViewSet):
    serializer_class = serializers.SSHConnectionSerializer
    queryset = models.SSHConnection.objects.select_related("client", "server")


class OperatingSystemViewSet(AppTrackerViewSet):
    serializer_class = serializers.OperatingSystemSerializer
    queryset = models.OperatingSystem.objects.order_by("name")


class RamViewSet(AppTrackerViewSet):
    serializer_class = serializers.RamSerializer
    queryset = models.Ram.objects.all()


class LanguageFrameworkSystemViewSet(AppTrackerViewSet):
    serializer_class = serializers.LanguageFrameworkSystemSerializer
    queryset = models.LanguageFrameworkSystem.objects.order_by("name")


class OrganizationalConceptViewSet(AppTrackerViewSet):
    serializer_class = serializers.OrganizationalConceptSerializer
    queryset = models.OrganizationalConcept.objects.prefetch_related(
        "applications"
    ).order_by("name")


class LabelViewSet(AppTrackerViewSet):
    serializer_class = serializers.LabelSerializer
    queryset = models.Label.objects.prefetch_related("application").order_by("name")


class NoteViewSet(AppTrackerViewSet):
    serializer_class = serializers.NoteSerializer
    queryset = models.Note.objects.select_related("application").order_by("-created")


class URLViewSet(AppTrackerViewSet):
    serializer_class = serializers.URLSerializer
    queryset = models.URL.objects.select_related("application")


class DjangoModelViewSet(AppTrackerViewSet):
    serializer_class = serializers.DjangoModelSerializer
    queryset = models.DjangoModel.objects.select_related("application").order_by("name")
