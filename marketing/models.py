"""marketing/models.py"""
from django.db import models
from django.conf import settings


class CampaignStatus(models.TextChoices):
    DRAFT     = "DRAFT",     "Draft"
    REVIEW    = "REVIEW",    "Under Review"
    APPROVED  = "APPROVED",  "Approved"
    PUBLISHED = "PUBLISHED", "Published"
    ARCHIVED  = "ARCHIVED",  "Archived"


class Campaign(models.Model):
    title       = models.CharField(max_length=200)
    description = models.TextField()
    status      = models.CharField(max_length=15, choices=CampaignStatus.choices,
                                   default=CampaignStatus.DRAFT)
    budget      = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    budget_approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="approved_budgets"
    )
    created_by  = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaigns"
    )
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="published_campaigns"
    )
    start_date  = models.DateField(null=True, blank=True)
    end_date    = models.DateField(null=True, blank=True)
    created_at  = models.DateTimeField(auto_now_add=True)
    updated_at  = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "campaigns"
        ordering = ["-created_at"]
