"""
insurance/models.py
"""
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal


class PolicyStatus(models.TextChoices):
    ACTIVE    = "ACTIVE",   "Active"
    LAPSED    = "LAPSED",   "Lapsed"
    CANCELLED = "CANCELLED","Cancelled"
    CLAIMED   = "CLAIMED",  "Claimed"


class InsurancePolicy(models.Model):
    policy_ref   = models.CharField(max_length=20, unique=True)
    member       = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     related_name="policies")
    cover_amount = models.DecimalField(max_digits=14, decimal_places=2,
                                       validators=[MinValueValidator(Decimal("1000"))])
    premium      = models.DecimalField(max_digits=10, decimal_places=2)
    status       = models.CharField(max_length=15, choices=PolicyStatus.choices,
                                    default=PolicyStatus.ACTIVE)
    start_date   = models.DateField()
    end_date     = models.DateField()
    created_by   = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     related_name="created_policies")
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "insurance_policies"


class ClaimStatus(models.TextChoices):
    OPEN     = "OPEN",     "Open"
    REVIEW   = "REVIEW",   "Under Review"
    APPROVED = "APPROVED", "Approved"
    SETTLED  = "SETTLED",  "Settled"
    REJECTED = "REJECTED", "Rejected"


class InsuranceClaim(models.Model):
    claim_ref    = models.CharField(max_length=20, unique=True)
    policy       = models.ForeignKey(InsurancePolicy, on_delete=models.PROTECT,
                                     related_name="claims")
    amount       = models.DecimalField(max_digits=14, decimal_places=2)
    description  = models.TextField()
    status       = models.CharField(max_length=10, choices=ClaimStatus.choices,
                                    default=ClaimStatus.OPEN)
    settled_by   = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                     null=True, blank=True, related_name="settled_claims")
    created_by   = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                     related_name="filed_claims")
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "insurance_claims"
