"""audit/views.py"""
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from .models import AuditLog
from .serializers import AuditLogSerializer
from accounts.permissions import CanViewAuditLogs


class AuditLogListView(generics.ListAPIView):
    """
    GET /api/audit/
    CEO → sees all logs.
    Manager → sees only their department's logs.
    """
    serializer_class   = AuditLogSerializer
    permission_classes = [IsAuthenticated, CanViewAuditLogs]

    def get_queryset(self):
        user = self.request.user
        qs   = AuditLog.objects.select_related("actor").all()

        if not user.is_ceo():
            qs = qs.filter(department=user.department)

        # Optional filters
        params = self.request.query_params
        if event_type := params.get("event_type"):
            qs = qs.filter(event_type=event_type.upper())
        if severity := params.get("severity"):
            qs = qs.filter(severity=severity.upper())
        if dept := params.get("department"):
            qs = qs.filter(department=dept.upper())

        return qs
