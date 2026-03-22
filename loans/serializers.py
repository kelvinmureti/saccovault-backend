"""loans/serializers.py"""
import re
from rest_framework import serializers
from .models import Loan, LoanRepayment, LoanStatus


class LoanSerializer(serializers.ModelSerializer):
    applicant_name = serializers.SerializerMethodField()
    approved_by_name = serializers.SerializerMethodField()
    approver_required = serializers.SerializerMethodField()

    class Meta:
        model  = Loan
        fields = [
            "id", "loan_ref", "applicant", "applicant_name",
            "amount", "interest_rate", "duration_months",
            "purpose", "status",
            "approved_by", "approved_by_name",
            "approver_required",
            "disbursed_at", "created_at",
        ]
        read_only_fields = ["id", "loan_ref", "approved_by", "disbursed_at", "created_at"]

    def get_applicant_name(self, obj):
        return obj.applicant.get_full_name()

    def get_approved_by_name(self, obj):
        return obj.approved_by.get_full_name() if obj.approved_by else None

    def get_approver_required(self, obj):
        """Tell the frontend which role is needed to approve this loan."""
        from accounts.permissions import (
            LOAN_MANAGER_THRESHOLD, LOAN_DEPUTY_CEO_THRESHOLD
        )
        amount = obj.amount
        if amount < LOAN_MANAGER_THRESHOLD:
            return "MANAGER"
        elif amount < LOAN_DEPUTY_CEO_THRESHOLD:
            return "DEPUTY_CEO"
        return "CEO"

    def validate_purpose(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Loan amount must be positive.")
        return value


class LoanCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Loan
        fields = ["applicant", "amount", "interest_rate", "duration_months", "purpose"]

    def validate_purpose(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()


class LoanRepaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model  = LoanRepayment
        fields = ["id", "loan", "amount", "paid_by", "created_at"]
        read_only_fields = ["id", "created_at"]
