"""marketing/serializers.py"""
import re
from rest_framework import serializers
from .models import Campaign, CampaignStatus


class CampaignSerializer(serializers.ModelSerializer):
    created_by_name     = serializers.SerializerMethodField()
    published_by_name   = serializers.SerializerMethodField()
    budget_approved_name = serializers.SerializerMethodField()

    class Meta:
        model  = Campaign
        fields = [
            "id", "title", "description", "status",
            "budget", "budget_approved_by", "budget_approved_name",
            "created_by", "created_by_name",
            "published_by", "published_by_name",
            "start_date", "end_date", "created_at",
        ]
        read_only_fields = [
            "id", "created_at", "created_by",
            "published_by", "budget_approved_by",
        ]

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name()

    def get_published_by_name(self, obj):
        return obj.published_by.get_full_name() if obj.published_by else None

    def get_budget_approved_name(self, obj):
        return obj.budget_approved_by.get_full_name() if obj.budget_approved_by else None

    def validate_title(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()

    def validate_description(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()


class CampaignCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Campaign
        fields = ["title", "description", "budget", "start_date", "end_date"]

    def validate_title(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()

    def validate_description(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()
