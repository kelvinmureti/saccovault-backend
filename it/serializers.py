"""it/serializers.py"""
import re
from rest_framework import serializers
from .models import Deployment, SystemConfig, DeploymentEnvironment


class DeploymentSerializer(serializers.ModelSerializer):
    deployed_by_name = serializers.SerializerMethodField()

    class Meta:
        model  = Deployment
        fields = [
            "id", "version", "environment", "status",
            "deployed_by", "deployed_by_name",
            "release_notes", "deployed_at",
        ]
        read_only_fields = ["id", "deployed_at", "deployed_by", "status"]

    def get_deployed_by_name(self, obj):
        return obj.deployed_by.get_full_name()

    def validate_version(self, value):
        if not re.match(r"^\d+\.\d+\.\d+", value):
            raise serializers.ValidationError("Version must follow semver format e.g. 2.4.1")
        return value

    def validate_release_notes(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()


class DeploymentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Deployment
        fields = ["version", "environment", "release_notes"]

    def validate_version(self, value):
        if not re.match(r"^\d+\.\d+\.\d+", value):
            raise serializers.ValidationError("Use semver format e.g. 2.4.1")
        return value


class SystemConfigSerializer(serializers.ModelSerializer):
    updated_by_name = serializers.SerializerMethodField()

    class Meta:
        model  = SystemConfig
        fields = ["id", "key", "value", "description", "updated_by", "updated_by_name", "updated_at"]
        read_only_fields = ["id", "updated_at", "updated_by"]

    def get_updated_by_name(self, obj):
        return obj.updated_by.get_full_name()

    def validate_key(self, value):
        return re.sub(r"[^A-Z0-9_]", "", value.upper())

    def validate_value(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()
