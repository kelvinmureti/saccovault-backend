"""
hr/models.py
"""
from django.db import models
from django.conf import settings


class ContractType(models.TextChoices):
    PERMANENT   = "PERMANENT",   "Permanent"
    CONTRACT    = "CONTRACT",    "Contract"
    INTERN      = "INTERN",      "Internship"
    PROBATION   = "PROBATION",   "Probation"


class EmploymentContract(models.Model):
    """HR manages one contract per staff member."""
    staff         = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="contract"
    )
    contract_type = models.CharField(max_length=15, choices=ContractType.choices)
    start_date    = models.DateField()
    end_date      = models.DateField(null=True, blank=True)
    gross_salary  = models.DecimalField(max_digits=12, decimal_places=2)
    is_active     = models.BooleanField(default=True)
    created_by    = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="created_contracts"
    )
    updated_by    = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name="updated_contracts"
    )
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "employment_contracts"

    def __str__(self):
        return f"{self.staff.get_full_name()} – {self.contract_type}"


class PayrollRun(models.Model):
    """Record of each payroll execution – Deputy CEO+ only."""
    run_ref      = models.CharField(max_length=20, unique=True)
    period_start = models.DateField()
    period_end   = models.DateField()
    total_amount = models.DecimalField(max_digits=14, decimal_places=2)
    run_by       = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payroll_runs"
    )
    notes        = models.TextField(blank=True)
    created_at   = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "payroll_runs"
        ordering = ["-created_at"]
