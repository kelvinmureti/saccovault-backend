"""audit/serializers.py"""
from rest_framework import serializers
from .models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    actor_name = serializers.SerializerMethodField()
    actor_email = serializers.SerializerMethodField()

    class Meta:
        model  = AuditLog
        fields = [
            "id", "actor_name", "actor_email",
            "event_type", "description", "department",
            "ip_address", "severity", "metadata", "timestamp",
        ]

    def get_actor_name(self, obj):
        return obj.actor.get_full_name() if obj.actor else "System"

    def get_actor_email(self, obj):
        return obj.actor.email if obj.actor else ""
