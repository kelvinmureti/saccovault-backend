"""hr/serializers.py"""
import re
from rest_framework import serializers
from .models import EmploymentContract, PayrollRun


class EmploymentContractSerializer(serializers.ModelSerializer):
    staff_name = serializers.SerializerMethodField()

    class Meta:
        model  = EmploymentContract
        fields = [
            "id", "staff", "staff_name", "contract_type",
            "start_date", "end_date", "gross_salary",
            "is_active", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "created_by", "updated_by"]

    def get_staff_name(self, obj):
        return obj.staff.get_full_name()

    def validate_gross_salary(self, value):
        if value <= 0:
            raise serializers.ValidationError("Salary must be positive.")
        return value


class PayrollRunSerializer(serializers.ModelSerializer):
    run_by_name = serializers.SerializerMethodField()

    class Meta:
        model  = PayrollRun
        fields = [
            "id", "run_ref", "period_start", "period_end",
            "total_amount", "run_by", "run_by_name", "notes", "created_at",
        ]
        read_only_fields = ["id", "run_ref", "created_at", "run_by"]

    def get_run_by_name(self, obj):
        return obj.run_by.get_full_name()

    def validate_notes(self, value):
        return re.sub(r"[<>\"'&;]", "", value).strip()
