"""
loans/models.py – Loan lifecycle
"""
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from decimal import Decimal


class LoanStatus(models.TextChoices):
    DRAFT     = "DRAFT",     "Draft"
    SUBMITTED = "SUBMITTED", "Submitted"
    APPROVED  = "APPROVED",  "Approved"
    DISBURSED = "DISBURSED", "Disbursed"
    ACTIVE    = "ACTIVE",    "Active"
    CLOSED    = "CLOSED",    "Closed"
    REJECTED  = "REJECTED",  "Rejected"
    OVERDUE   = "OVERDUE",   "Overdue"


class Loan(models.Model):
    loan_ref      = models.CharField(max_length=20, unique=True, db_index=True)
    applicant     = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="loans"
    )
    amount        = models.DecimalField(
        max_digits=14, decimal_places=2,
        validators=[MinValueValidator(Decimal("1000"))]
    )
    interest_rate = models.DecimalField(
        max_digits=5, decimal_places=2,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("30"))],
        default=Decimal("12.00"),
    )
    duration_months = models.PositiveIntegerField()
    purpose       = models.TextField()
    status        = models.CharField(max_length=15, choices=LoanStatus.choices,
                                     default=LoanStatus.DRAFT)
    approved_by   = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="approved_loans"
    )
    disbursed_at  = models.DateTimeField(null=True, blank=True)
    created_by    = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_loans"
    )
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "loans"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.loan_ref} – KSh {self.amount:,} ({self.status})"

    def save(self, *args, **kwargs):
        if not self.loan_ref:
            self.loan_ref = f"LN-{str(self.pk or 0).zfill(5)}" if self.pk else "LN-TMP"
        super().save(*args, **kwargs)
        if self.loan_ref == "LN-TMP":
            self.loan_ref = f"LN-{str(self.pk).zfill(5)}"
            super().save(update_fields=["loan_ref"])


class LoanRepayment(models.Model):
    loan       = models.ForeignKey(Loan, on_delete=models.PROTECT, related_name="repayments")
    amount     = models.DecimalField(max_digits=14, decimal_places=2)
    paid_by    = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "loan_repayments"
