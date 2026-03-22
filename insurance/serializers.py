"""
insurance/serializers.py
"""
import re
from rest_framework import serializers
from .models import InsurancePolicy, InsuranceClaim, ClaimStatus
from accounts.permissions import INSURANCE_MANAGER_LIMIT


class InsurancePolicySerializer(serializers.ModelSerializer):
    member_name    = serializers.SerializerMethodField()
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model  = InsurancePolicy
        fields = [
            "id", "policy_ref", "member", "member_name",
            "cover_amount", "premium", "status",
            "start_date", "end_date",
            "created_by", "created_by_name", "created_at",
        ]
        read_only_fields = ["id", "policy_ref", "created_at", "created_by"]

    def get_member_name(self, obj):
        return obj.member.get_full_name()

    def get_created_by_name(self, obj):
        return obj.created_by.get_full_name()


class InsurancePolicyCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = InsurancePolicy
        fields = ["member", "cover_amount", "premium", "start_date", "end_date"]

    def validate_cover_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Cover amount must be positive.")
        return value

    def validate(self, data):
        if data["start_date"] >= data["end_date"]:
            raise serializers.ValidationError("End date must be after start date.")
        return data


class InsuranceClaimSerializer(serializers.ModelSerializer):
    policy_ref     = serializers.SerializerMethodField()
    member_name    = serializers.SerializerMethodField()
    settled_by_name = serializers.SerializerMethodField()
    approver_required = serializers.SerializerMethodField()

    class Meta:
        model  = InsuranceClaim
        fields = [
            "id", "claim_ref", "policy", "policy_ref",
            "member_name", "amount", "description",
            "status", "settled_by", "settled_by_name",
            "approver_required", "created_at",
        ]
        read_only_fields = ["id", "claim_ref", "settled_by", "created_at"]

    def get_policy_ref(self, obj):
        return obj.policy.policy_ref

    def get_member_name(self, obj):
        return obj.policy.member.get_full_name()

    def get_settled_by_name(self, obj):
        return obj.settled_by.get_full_name() if obj.settled_by else None

    def get_approver_required(self, obj):
        return "MANAGER" if obj.amount < INSURANCE_MANAGER_LIMIT else "DEPUTY_CEO"

    def validate_description(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Claim amount must be positive.")
        return value


class InsuranceClaimCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = InsuranceClaim
        fields = ["policy", "amount", "description"]

    def validate_description(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Claim amount must be positive.")
        return value
