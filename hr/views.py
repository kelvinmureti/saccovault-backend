"""
hr/views.py
───────────
Human Resources endpoints.
  - View records   → Any HR staff or Executive
  - Edit contracts → HR Manager+
  - Run payroll    → Deputy CEO+
  - Terminate staff → CEO only
"""
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    IsHRDepartment, IsManagerOrAbove, CanManageStaff,
    CanRunPayroll, IsCEO,
)
from accounts.views import _get_client_ip
from audit.signals import log_event
from .models import EmploymentContract, PayrollRun
from .serializers import EmploymentContractSerializer, PayrollRunSerializer


# ── Contracts ─────────────────────────────────────────────────────────────────

class ContractListView(generics.ListAPIView):
    """GET /api/hr/contracts/"""
    serializer_class   = EmploymentContractSerializer
    permission_classes = [IsAuthenticated, IsHRDepartment]

    def get_queryset(self):
        return EmploymentContract.objects.select_related("staff", "created_by").all()


class ContractCreateView(generics.CreateAPIView):
    """POST /api/hr/contracts/ – HR Manager+ only."""
    serializer_class   = EmploymentContractSerializer
    permission_classes = [IsAuthenticated, IsHRDepartment, IsManagerOrAbove]

    def perform_create(self, serializer):
        contract = serializer.save(created_by=self.request.user)
        log_event(
            actor=self.request.user,
            event_type="CONTRACT_CREATED",
            description=f"Contract created for {contract.staff.get_full_name()} "
                        f"({contract.contract_type})",
            ip_address=_get_client_ip(self.request),
            severity="INFO",
        )


class ContractUpdateView(generics.UpdateAPIView):
    """
    PATCH /api/hr/contracts/<pk>/
    HR Manager+ can edit contracts.
    CanManageStaff.has_object_permission enforces edit_contract action.
    """
    serializer_class   = EmploymentContractSerializer
    permission_classes = [IsAuthenticated, IsHRDepartment, CanManageStaff]
    queryset           = EmploymentContract.objects.all()

    def perform_update(self, serializer):
        contract = serializer.save(updated_by=self.request.user)
        log_event(
            actor=self.request.user,
            event_type="CONTRACT_UPDATED",
            description=f"Contract updated for {contract.staff.get_full_name()}",
            ip_address=_get_client_ip(self.request),
            severity="INFO",
        )


# ── Terminate Staff ───────────────────────────────────────────────────────────

class TerminateStaffView(APIView):
    """
    POST /api/hr/staff/<pk>/terminate/
    CEO only.
    """
    permission_classes = [IsAuthenticated, IsCEO]

    def post(self, request, pk):
        from accounts.models import User, StaffProfile

        try:
            user    = User.objects.get(pk=pk)
            profile = user.profile
        except (User.DoesNotExist, StaffProfile.DoesNotExist):
            return Response({"detail": "Staff not found."}, status=status.HTTP_404_NOT_FOUND)

        if user == request.user:
            return Response(
                {"detail": "You cannot terminate your own account."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_active    = False
        profile.is_active = False
        user.save()
        profile.save()

        # Deactivate their contract
        EmploymentContract.objects.filter(staff=user).update(is_active=False)

        log_event(
            actor=request.user,
            event_type="STAFF_TERMINATED",
            description=f"Staff {user.get_full_name()} ({user.email}) terminated by CEO",
            ip_address=_get_client_ip(request),
            severity="CRITICAL",
            metadata={"terminated_user_id": user.pk, "email": user.email},
        )
        return Response({"detail": f"{user.get_full_name()} has been terminated."})


# ── Payroll ───────────────────────────────────────────────────────────────────

class PayrollRunListView(generics.ListAPIView):
    """GET /api/hr/payroll/ – Deputy CEO+ only."""
    serializer_class   = PayrollRunSerializer
    permission_classes = [IsAuthenticated, IsHRDepartment, CanRunPayroll]
    queryset           = PayrollRun.objects.select_related("run_by").all()


class PayrollRunCreateView(generics.CreateAPIView):
    """POST /api/hr/payroll/ – execute a payroll run. Deputy CEO+ only."""
    serializer_class   = PayrollRunSerializer
    permission_classes = [IsAuthenticated, IsHRDepartment, CanRunPayroll]

    def perform_create(self, serializer):
        import random, string
        ref     = "PAY-" + "".join(random.choices(string.digits, k=6))
        payroll = serializer.save(run_by=self.request.user, run_ref=ref)

        log_event(
            actor=self.request.user,
            event_type="PAYROLL_RUN",
            description=(
                f"Payroll {payroll.run_ref} executed by {self.request.user.get_full_name()} "
                f"– Total KSh {payroll.total_amount:,}"
            ),
            ip_address=_get_client_ip(self.request),
            severity="INFO",
            metadata={
                "run_ref": payroll.run_ref,
                "period": f"{payroll.period_start} to {payroll.period_end}",
                "total": str(payroll.total_amount),
            },
        )
