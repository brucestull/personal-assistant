# app_tracker/api/serializers.py

from rest_framework import serializers

from app_tracker import models

READ_ONLY = ["id", "created", "updated"]


class OperatingSystemSerializer(serializers.ModelSerializer):
    host_count = serializers.IntegerField(source="host_set.count", read_only=True)

    class Meta:
        model = models.OperatingSystem
        fields = ["id", "name", "code_name", "host_count"]
        read_only_fields = ["id"]


class RamSerializer(serializers.ModelSerializer):
    host_count = serializers.IntegerField(source="hosts.count", read_only=True)

    class Meta:
        model = models.Ram
        fields = ["id", "name", "host_count", "created", "updated"]
        read_only_fields = READ_ONLY


class LanguageFrameworkSystemSerializer(serializers.ModelSerializer):
    application_count = serializers.IntegerField(
        source="applications.count", read_only=True
    )

    class Meta:
        model = models.LanguageFrameworkSystem
        fields = ["id", "name", "application_count", "created", "updated"]
        read_only_fields = READ_ONLY


class OrganizationalConceptSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.OrganizationalConcept
        fields = ["id", "name", "description", "applications", "created", "updated"]
        read_only_fields = READ_ONLY


class LabelSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.Label
        fields = [
            "id",
            "name",
            "hue",
            "description",
            "application",
            "created",
            "updated",
        ]
        read_only_fields = READ_ONLY


class NoteSerializer(serializers.ModelSerializer):
    application_name = serializers.CharField(
        source="application.name", read_only=True, allow_null=True
    )

    class Meta:
        model = models.Note
        fields = [
            "id",
            "title",
            "content",
            "application",
            "application_name",
            "created",
            "updated",
        ]
        read_only_fields = READ_ONLY


class URLSerializer(serializers.ModelSerializer):
    application_name = serializers.CharField(
        source="application.name", read_only=True, allow_null=True
    )

    class Meta:
        model = models.URL
        fields = [
            "id",
            "label",
            "url",
            "url_type",
            "description",
            "application",
            "application_name",
            "created",
            "updated",
        ]
        read_only_fields = READ_ONLY


class HostSerializer(serializers.ModelSerializer):
    operating_system_name = serializers.CharField(
        source="operating_system.name", read_only=True, allow_null=True
    )
    ram_name = serializers.CharField(source="ram.name", read_only=True, allow_null=True)

    class Meta:
        model = models.Host
        fields = [
            "id",
            "name",
            "host_name",
            "description",
            "status",
            "archived_at",
            "environment",
            "form_factor",
            "ip_address",
            "mac_address",
            "operating_system",
            "operating_system_name",
            "ram",
            "ram_name",
            "applications",
            "notes",
            "created",
            "updated",
        ]
        read_only_fields = READ_ONLY


class SSHConnectionSerializer(serializers.ModelSerializer):
    client_name = serializers.CharField(source="client.__str__", read_only=True)
    server_name = serializers.CharField(source="server.__str__", read_only=True)

    class Meta:
        model = models.SSHConnection
        fields = [
            "id",
            "client",
            "client_name",
            "server",
            "server_name",
            "key_filename",
            "key_comment",
            "encryption_algorithm",
            "passphrase_protected",
            "created",
            "updated",
        ]
        read_only_fields = READ_ONLY


class ProjectSerializer(serializers.ModelSerializer):
    """
    `applications` is the reverse side of `Application.project`; it is
    exposed here as a writable list of application ids.

    `owner` may be omitted on create; the requesting user becomes the owner.
    """

    owner = serializers.PrimaryKeyRelatedField(
        many=True,
        required=False,
        queryset=models.Project._meta.get_field("owner").related_model.objects.all(),
    )
    applications = serializers.PrimaryKeyRelatedField(
        many=True, required=False, queryset=models.Application.objects.all()
    )

    class Meta:
        model = models.Project
        fields = [
            "id",
            "name",
            "description",
            "owner",
            "applications",
            "created",
            "updated",
        ]
        read_only_fields = READ_ONLY

    def create(self, validated_data):
        applications = validated_data.pop("applications", None)
        owners = validated_data.pop("owner", None)
        project = models.Project.objects.create(**validated_data)
        if not owners:
            request = self.context.get("request")
            owners = [request.user] if request else []
        project.owner.set(owners)
        if applications is not None:
            project.applications.set(applications)
        return project

    def update(self, instance, validated_data):
        applications = validated_data.pop("applications", None)
        project = super().update(instance, validated_data)
        if applications is not None:
            project.applications.set(applications)
        return project


class DjangoModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = models.DjangoModel
        fields = [
            "id",
            "name",
            "description",
            "is_current_model",
            "application",
            "created",
            "updated",
        ]
        read_only_fields = READ_ONLY


class ApplicationSerializer(serializers.ModelSerializer):
    # Read-only views of reverse relations, for convenience.
    hosts = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    notes = serializers.PrimaryKeyRelatedField(many=True, read_only=True)
    urls = serializers.PrimaryKeyRelatedField(many=True, read_only=True)

    class Meta:
        model = models.Application
        fields = "__all__"
        read_only_fields = READ_ONLY
