"""
accounts/serializers.py
───────────────────────
Serializers for User, StaffProfile, registration, and JWT customisation.
Input validation prevents XSS and enforces data integrity.
"""
import re
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import User, StaffProfile, LoginAttempt, Department, Role


# ── Helpers ──────────────────────────────────────────────────────────────────

def _strip_xss(value: str) -> str:
    """Remove HTML tags and dangerous characters to prevent XSS."""
    return re.sub(r"[<>\"'&;]", "", value).strip()


# ── JWT Customisation ─────────────────────────────────────────────────────────

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Adds role, department, staff_id, and full_name to the JWT payload
    so the React frontend can drive UI permissions client-side.
    (Server-side permissions are ALWAYS the authoritative check.)
    """
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["full_name"]   = user.get_full_name()
        token["email"]       = user.email
        token["role"]        = user.role or ""
        token["department"]  = user.department or ""
        try:
            token["staff_id"] = user.profile.staff_id
        except StaffProfile.DoesNotExist:
            token["staff_id"] = ""
        return token


# ── Staff Profile ─────────────────────────────────────────────────────────────

class StaffProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model  = StaffProfile
        fields = [
            "staff_id", "department", "role",
            "phone", "national_id", "date_hired", "is_active",
        ]
        read_only_fields = ["staff_id"]

    def validate_phone(self, value):
        # Allow only digits, +, spaces, dashes
        if value and not re.match(r"^[\d\s+\-()]{7,20}$", value):
            raise serializers.ValidationError("Invalid phone number format.")
        return value

    def validate_national_id(self, value):
        if value and not re.match(r"^[A-Z0-9]{6,20}$", value.upper()):
            raise serializers.ValidationError("Invalid national ID format.")
        return value.upper()


# ── User ──────────────────────────────────────────────────────────────────────

class UserSerializer(serializers.ModelSerializer):
    profile    = StaffProfileSerializer(read_only=True)
    full_name  = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = [
            "id", "email", "first_name", "last_name",
            "full_name", "is_active", "date_joined", "profile",
        ]
        read_only_fields = ["id", "date_joined"]

    def get_full_name(self, obj):
        return obj.get_full_name()

    def validate_first_name(self, value):
        return _strip_xss(value)

    def validate_last_name(self, value):
        return _strip_xss(value)

    def validate_email(self, value):
        return value.lower().strip()


class UserListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views."""
    role        = serializers.SerializerMethodField()
    department  = serializers.SerializerMethodField()
    staff_id    = serializers.SerializerMethodField()

    class Meta:
        model  = User
        fields = ["id", "email", "first_name", "last_name", "role", "department", "staff_id", "is_active"]

    def get_role(self, obj):
        return obj.role or ""

    def get_department(self, obj):
        return obj.department or ""

    def get_staff_id(self, obj):
        try:
            return obj.profile.staff_id
        except StaffProfile.DoesNotExist:
            return ""


# ── Registration ──────────────────────────────────────────────────────────────

class RegisterStaffSerializer(serializers.Serializer):
    """
    Used by HR / CEO to onboard new staff.
    Validates password strength + creates User + StaffProfile atomically.
    """
    email        = serializers.EmailField()
    first_name   = serializers.CharField(max_length=100)
    last_name    = serializers.CharField(max_length=100)
    password     = serializers.CharField(write_only=True, min_length=12, style={"input_type": "password"})
    confirm_password = serializers.CharField(write_only=True, style={"input_type": "password"})

    # Profile fields
    department   = serializers.ChoiceField(choices=Department.choices)
    role         = serializers.ChoiceField(choices=Role.choices, default=Role.EMPLOYEE)
    phone        = serializers.CharField(required=False, allow_blank=True)
    national_id  = serializers.CharField(required=False, allow_blank=True)
    date_hired   = serializers.DateField(required=False, allow_null=True)

    def validate_email(self, value):
        value = value.lower().strip()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_first_name(self, value):
        return _strip_xss(value)

    def validate_last_name(self, value):
        return _strip_xss(value)

    def validate_password(self, value):
        validate_password(value)   # runs all AUTH_PASSWORD_VALIDATORS
        return value

    def validate(self, data):
        if data["password"] != data["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})

        # Only CEO can create another CEO or Deputy CEO
        request = self.context.get("request")
        if data["role"] in (Role.CEO, Role.DEPUTY_CEO):
            if not request or request.user.role != Role.CEO:
                raise serializers.ValidationError(
                    {"role": "Only the CEO can assign executive roles."}
                )
        return data

    def create(self, validated_data):
        from django.db import transaction
        import uuid

        validated_data.pop("confirm_password")
        profile_fields = {
            k: validated_data.pop(k)
            for k in ["department", "role", "phone", "national_id", "date_hired"]
            if k in validated_data
        }

        with transaction.atomic():
            user = User.objects.create_user(**validated_data)
            # Auto-generate staff_id
            dept_prefix = profile_fields.get("department", "STF")[:3]
            staff_id = f"{dept_prefix}-{str(user.pk).zfill(5)}"
            StaffProfile.objects.create(
                user=user,
                staff_id=staff_id,
                **profile_fields,
            )
        return user


# ── Password Change ───────────────────────────────────────────────────────────

class ChangePasswordSerializer(serializers.Serializer):
    old_password     = serializers.CharField(write_only=True)
    new_password     = serializers.CharField(write_only=True, min_length=12)
    confirm_password = serializers.CharField(write_only=True)

    def validate_new_password(self, value):
        validate_password(value)
        return value

    def validate(self, data):
        if data["new_password"] != data["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        if data["old_password"] == data["new_password"]:
            raise serializers.ValidationError({"new_password": "New password must differ from old."})
        return data


# ── Login Attempt ─────────────────────────────────────────────────────────────

class LoginAttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model  = LoginAttempt
        fields = ["email", "ip_address", "status", "timestamp"]
        read_only_fields = fields
