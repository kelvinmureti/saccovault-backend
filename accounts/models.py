"""
accounts/models.py
─────────────────
Custom User model + StaffProfile with department & role.
Passwords are hashed with BCryptSHA256 (configured in settings).
"""
from django.contrib.auth.models import AbstractBaseUser, PermissionsMixin, BaseUserManager
from django.db import models
from django.utils import timezone


# ── Choices ──────────────────────────────────────────────────────────────────

class Department(models.TextChoices):
    EXECUTIVE   = "EXECUTIVE",  "Executive"
    HR          = "HR",         "Human Resources"
    LOANS       = "LOANS",      "Loans"
    MARKETING   = "MARKETING",  "Marketing"
    INSURANCE   = "INSURANCE",  "Insurance"
    IT          = "IT",         "Information Technology"


class Role(models.TextChoices):
    CEO         = "CEO",         "Chief Executive Officer"
    DEPUTY_CEO  = "DEPUTY_CEO",  "Deputy CEO"
    MANAGER     = "MANAGER",     "Manager"
    EMPLOYEE    = "EMPLOYEE",    "Employee"


# ── User Manager ──────────────────────────────────────────────────────────────

class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)   # bcrypt hashing via PASSWORD_HASHERS
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(email, password, **extra_fields)


# ── Custom User ──────────────────────────────────────────────────────────────

class User(AbstractBaseUser, PermissionsMixin):
    """
    Email-based user model.
    Passwords are NEVER stored in plaintext – BCryptSHA256PasswordHasher
    applies bcrypt (cost factor 12) before saving.
    """
    email        = models.EmailField(unique=True)
    first_name   = models.CharField(max_length=100)
    last_name    = models.CharField(max_length=100)
    is_active    = models.BooleanField(default=True)
    is_staff     = models.BooleanField(default=False)
    date_joined  = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD  = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    class Meta:
        db_table = "users"
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return f"{self.get_full_name()} <{self.email}>"

    def get_full_name(self):
        return f"{self.first_name} {self.last_name}".strip()

    # ── Convenience role helpers ─────────────────────────────────────────────
    @property
    def role(self):
        try:
            return self.profile.role
        except StaffProfile.DoesNotExist:
            return None

    @property
    def department(self):
        try:
            return self.profile.department
        except StaffProfile.DoesNotExist:
            return None

    def is_ceo(self):
        return self.role == Role.CEO

    def is_deputy_ceo(self):
        return self.role == Role.DEPUTY_CEO

    def is_manager(self):
        return self.role == Role.MANAGER

    def is_executive(self):
        return self.role in (Role.CEO, Role.DEPUTY_CEO)

    def has_min_role(self, min_role: str) -> bool:
        """Check if user's role is at least `min_role` in the hierarchy."""
        hierarchy = [Role.EMPLOYEE, Role.MANAGER, Role.DEPUTY_CEO, Role.CEO]
        try:
            return hierarchy.index(self.role) >= hierarchy.index(min_role)
        except ValueError:
            return False


# ── Staff Profile ─────────────────────────────────────────────────────────────

class StaffProfile(models.Model):
    """
    One-to-one extension of User.
    Stores department membership and organisational role.
    The combination (department, role) drives all RBAC checks.
    """
    user          = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    staff_id      = models.CharField(max_length=20, unique=True)   # e.g. STF-00042
    department    = models.CharField(max_length=20, choices=Department.choices)
    role          = models.CharField(max_length=20, choices=Role.choices, default=Role.EMPLOYEE)
    phone         = models.CharField(max_length=20, blank=True)
    national_id   = models.CharField(max_length=20, unique=True, blank=True)
    date_hired    = models.DateField(null=True, blank=True)
    is_active     = models.BooleanField(default=True)
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "staff_profiles"

    def __str__(self):
        return f"{self.staff_id} – {self.user.get_full_name()} ({self.role} / {self.department})"


# ── Login Attempt Log ─────────────────────────────────────────────────────────

class LoginAttempt(models.Model):
    """Immutable record of every login attempt (success & failure)."""
    STATUS_SUCCESS = "SUCCESS"
    STATUS_FAILED  = "FAILED"
    STATUS_LOCKED  = "LOCKED"
    STATUS_CHOICES = [
        (STATUS_SUCCESS, "Success"),
        (STATUS_FAILED,  "Failed"),
        (STATUS_LOCKED,  "Account Locked"),
    ]

    email      = models.EmailField()
    ip_address = models.GenericIPAddressField(null=True)
    user_agent = models.TextField(blank=True)
    status     = models.CharField(max_length=10, choices=STATUS_CHOICES)
    timestamp  = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table  = "login_attempts"
        ordering  = ["-timestamp"]

    def __str__(self):
        return f"{self.email} – {self.status} at {self.timestamp}"
