"""
audit/models.py + audit/signals.py
────────────────────────────────────
Immutable, append-only audit trail.
Every privileged action writes a record here via log_event().
The AuditLog table has NO update/delete permissions at the DB level.
"""
from django.db import models
from django.conf import settings


class AuditLog(models.Model):
    """
    Immutable audit record.
    Rows are INSERT-only – no UPDATE or DELETE allowed.
    PostgreSQL row-level security enforces this in production.
    """
    SEVERITY_INFO     = "INFO"
    SEVERITY_WARNING  = "WARNING"
    SEVERITY_CRITICAL = "CRITICAL"
    SEVERITY_CHOICES  = [
        (SEVERITY_INFO,     "Info"),
        (SEVERITY_WARNING,  "Warning"),
        (SEVERITY_CRITICAL, "Critical"),
    ]

    actor        = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="audit_logs",
    )
    event_type   = models.CharField(max_length=50, db_index=True)
    description  = models.TextField()
    department   = models.CharField(max_length=20, blank=True, db_index=True)
    ip_address   = models.GenericIPAddressField(null=True, blank=True)
    user_agent   = models.TextField(blank=True)
    severity     = models.CharField(max_length=10, choices=SEVERITY_CHOICES, default=SEVERITY_INFO)
    metadata     = models.JSONField(default=dict, blank=True)  # extra structured data
    timestamp    = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        db_table  = "audit_logs"
        ordering  = ["-timestamp"]
        # Hint for DBA: add row-level security policy in PostgreSQL:
        # CREATE POLICY audit_insert_only ON audit_logs FOR ALL USING (false) WITH CHECK (true);

    def __str__(self):
        return f"[{self.severity}] {self.event_type} – {self.timestamp:%Y-%m-%d %H:%M:%S}"

    def save(self, *args, **kwargs):
        if self.pk:
            raise PermissionError("Audit log records are immutable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise PermissionError("Audit log records cannot be deleted.")
