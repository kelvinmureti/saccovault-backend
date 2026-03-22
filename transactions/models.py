"""
transactions/models.py
──────────────────────
Financial transaction ledger. Every deposit, withdrawal, transfer,
and loan repayment creates an immutable record here.
"""
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal


class TransactionType(models.TextChoices):
    DEPOSIT         = "DEPOSIT",          "Deposit"
    WITHDRAWAL      = "WITHDRAWAL",       "Withdrawal"
    LOAN_DISBURSE   = "LOAN_DISBURSE",    "Loan Disbursement"
    LOAN_REPAYMENT  = "LOAN_REPAYMENT",   "Loan Repayment"
    SHARES_BUY      = "SHARES_BUY",       "Share Purchase"
    INSURANCE_PREM  = "INSURANCE_PREM",   "Insurance Premium"
    CLAIM_PAYOUT    = "CLAIM_PAYOUT",     "Insurance Claim Payout"
    INTERNAL        = "INTERNAL",         "Internal Transfer"


class TransactionStatus(models.TextChoices):
    PENDING   = "PENDING",   "Pending"
    POSTED    = "POSTED",    "Posted"
    FLAGGED   = "FLAGGED",   "Flagged"
    REVERSED  = "REVERSED",  "Reversed"
    FAILED    = "FAILED",    "Failed"


class Transaction(models.Model):
    """Core financial ledger record."""
    txn_ref       = models.CharField(max_length=20, unique=True, db_index=True)  # e.g. TXN-8821
    txn_type      = models.CharField(max_length=20, choices=TransactionType.choices)
    status        = models.CharField(max_length=10, choices=TransactionStatus.choices,
                                     default=TransactionStatus.PENDING)
    amount        = models.DecimalField(max_digits=14, decimal_places=2,
                                        validators=[MinValueValidator(Decimal("0.01"))])
    member        = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="transactions",
    )
    initiated_by  = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="initiated_transactions",
        null=True, blank=True,
    )
    description   = models.TextField(blank=True)
    ip_address    = models.GenericIPAddressField(null=True, blank=True)
    device_info   = models.TextField(blank=True)
    is_flagged    = models.BooleanField(default=False)
    flag_reason   = models.TextField(blank=True)
    created_at    = models.DateTimeField(auto_now_add=True)
    posted_at     = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "transactions"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.txn_ref} – {self.txn_type} KSh {self.amount:,}"

    def save(self, *args, **kwargs):
        if not self.txn_ref:
            self.txn_ref = self._generate_ref()
        super().save(*args, **kwargs)

    @staticmethod
    def _generate_ref():
        import random, string
        suffix = "".join(random.choices(string.digits, k=6))
        return f"TXN-{suffix}"
