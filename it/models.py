"""it/models.py"""
from django.db import models
from django.conf import settings


class DeploymentEnvironment(models.TextChoices):
    DEVELOPMENT = "DEV",     "Development"
    STAGING     = "STAGING", "Staging"
    PRODUCTION  = "PROD",    "Production"


class DeploymentStatus(models.TextChoices):
    PENDING   = "PENDING",   "Pending"
    RUNNING   = "RUNNING",   "Running"
    SUCCESS   = "SUCCESS",   "Success"
    FAILED    = "FAILED",    "Failed"
    ROLLED_BACK = "ROLLED_BACK", "Rolled Back"


class Deployment(models.Model):
    """
    Every production deployment is gated by CanDeployToProduction.
    Staging can be done by any IT engineer.
    """
    version       = models.CharField(max_length=30)
    environment   = models.CharField(max_length=10, choices=DeploymentEnvironment.choices)
    status        = models.CharField(max_length=15, choices=DeploymentStatus.choices,
                                     default=DeploymentStatus.PENDING)
    deployed_by   = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="deployments"
    )
    release_notes = models.TextField(blank=True)
    deployed_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "deployments"
        ordering = ["-deployed_at"]

    def __str__(self):
        return f"v{self.version} → {self.environment} ({self.status})"


class SystemConfig(models.Model):
    """
    Key-value system configuration.
    CEO + IT Admin only – CanAccessDatabaseConfig enforces this.
    """
    key         = models.CharField(max_length=100, unique=True)
    value       = models.TextField()
    description = models.TextField(blank=True)
    updated_by  = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="config_changes"
    )
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "system_config"

    def __str__(self):
        return f"{self.key} = {self.value[:50]}"
