"""transactions/serializers.py"""
import re
from rest_framework import serializers
from .models import Transaction, TransactionStatus


class TransactionSerializer(serializers.ModelSerializer):
    member_name     = serializers.SerializerMethodField()
    initiated_name  = serializers.SerializerMethodField()

    class Meta:
        model  = Transaction
        fields = [
            "id", "txn_ref", "txn_type", "status",
            "amount", "member", "member_name",
            "initiated_by", "initiated_name",
            "description", "is_flagged", "flag_reason",
            "created_at", "posted_at",
        ]
        read_only_fields = ["id", "txn_ref", "created_at", "posted_at", "is_flagged"]

    def get_member_name(self, obj):
        return obj.member.get_full_name()

    def get_initiated_name(self, obj):
        return obj.initiated_by.get_full_name() if obj.initiated_by else "Self-service"

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be greater than zero.")
        if value > 10_000_000:
            raise serializers.ValidationError("Amount exceeds single-transaction limit.")
        return value

    def validate_description(self, value):
        # Strip HTML/script tags – XSS prevention
        return re.sub(r"[<>\"'&;]", "", value).strip()


class TransactionCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Transaction
        fields = ["txn_type", "amount", "member", "description"]

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Amount must be positive.")
        return value

    def validate_description(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()
