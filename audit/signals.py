"""
audit/signals.py
────────────────
Central log_event() helper.
Import and call from any view, serializer, or model signal.

Usage:
    from audit.signals import log_event

    log_event(
        actor=request.user,
        event_type="LOAN_APPROVED",
        description=f"Loan #{loan.id} approved – KSh {loan.amount:,}",
        ip_address=ip,
        severity="INFO",
        metadata={"loan_id": loan.id, "amount": str(loan.amount)},
    )
"""
from __future__ import annotations
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from accounts.models import User

logger = logging.getLogger("saccovault.audit")


def log_event(
    *,
    actor: "User | None",
    event_type: str,
    description: str,
    ip_address: str = "",
    severity: str = "INFO",
    metadata: dict | None = None,
    user_agent: str = "",
) -> None:
    """
    Write an immutable AuditLog row.
    Fails silently (logs to stderr) so audit errors never break primary flow.
    """
    try:
        from audit.models import AuditLog

        department = ""
        if actor and hasattr(actor, "department"):
            department = actor.department or ""

        AuditLog.objects.create(
            actor=actor,
            event_type=event_type.upper(),
            description=description,
            department=department,
            ip_address=ip_address or None,
            user_agent=user_agent,
            severity=severity.upper(),
            metadata=metadata or {},
        )
    except Exception as exc:
        logger.error("Failed to write audit log [%s]: %s", event_type, exc)
