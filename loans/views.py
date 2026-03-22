"""
loans/views.py
──────────────
Loan approval enforces amount thresholds server-side using
CanApproveLoan permission class. The UI escalation matches exactly.
"""
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    IsLoansDepartment, IsManagerOrAbove, CanApproveLoan,
    IsOwnerOrManagerAbove,
)
from accounts.views import _get_client_ip
from audit.signals import log_event
from .models import Loan, LoanRepayment, LoanStatus
from .serializers import LoanSerializer, LoanCreateSerializer, LoanRepaymentSerializer


class LoanListView(generics.ListAPIView):
    """GET /api/loans/ – list loans scoped by department."""
    serializer_class   = LoanSerializer
    permission_classes = [IsAuthenticated, IsLoansDepartment]

    def get_queryset(self):
        qs = Loan.objects.select_related("applicant", "approved_by").all()
        if status_filter := self.request.query_params.get("status"):
            qs = qs.filter(status=status_filter.upper())
        return qs


class LoanCreateView(generics.CreateAPIView):
    """POST /api/loans/ – submit a loan application."""
    serializer_class   = LoanCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        loan = serializer.save(
            created_by=self.request.user,
            status=LoanStatus.SUBMITTED,
        )
        log_event(
            actor=self.request.user,
            event_type="LOAN_SUBMITTED",
            description=f"Loan {loan.loan_ref} submitted – KSh {loan.amount:,}",
            ip_address=_get_client_ip(self.request),
            severity="INFO",
            metadata={"loan_ref": loan.loan_ref, "amount": str(loan.amount)},
        )


class LoanApproveView(APIView):
    """
    PATCH /api/loans/<pk>/approve/
    CanApproveLoan checks the loan amount against the caller's role.
    Threshold enforcement is server-side – NOT just UI gating.
    """
    permission_classes = [IsAuthenticated, IsLoansDepartment, CanApproveLoan]

    def patch(self, request, pk):
        try:
            loan = Loan.objects.get(pk=pk, status=LoanStatus.SUBMITTED)
        except Loan.DoesNotExist:
            return Response({"detail": "Loan not found or not pending approval."},
                            status=status.HTTP_404_NOT_FOUND)

        # Object-level permission check
        self.check_object_permissions(request, loan)

        loan.status      = LoanStatus.APPROVED
        loan.approved_by = request.user
        loan.save()

        log_event(
            actor=request.user,
            event_type="LOAN_APPROVED",
            description=f"Loan {loan.loan_ref} approved by {request.user.get_full_name()} "
                        f"(KSh {loan.amount:,})",
            ip_address=_get_client_ip(request),
            severity="INFO",
            metadata={
                "loan_ref": loan.loan_ref,
                "amount": str(loan.amount),
                "approver_role": request.user.role,
            },
        )
        return Response(LoanSerializer(loan).data)


class LoanRejectView(APIView):
    """PATCH /api/loans/<pk>/reject/"""
    permission_classes = [IsAuthenticated, IsManagerOrAbove, IsLoansDepartment]

    def patch(self, request, pk):
        try:
            loan = Loan.objects.get(pk=pk, status__in=[LoanStatus.SUBMITTED, LoanStatus.DRAFT])
        except Loan.DoesNotExist:
            return Response({"detail": "Loan not found."}, status=status.HTTP_404_NOT_FOUND)

        loan.status = LoanStatus.REJECTED
        loan.save()

        log_event(
            actor=request.user,
            event_type="LOAN_REJECTED",
            description=f"Loan {loan.loan_ref} rejected by {request.user.get_full_name()}",
            ip_address=_get_client_ip(request),
            severity="WARNING",
            metadata={"loan_ref": loan.loan_ref},
        )
        return Response({"detail": "Loan rejected."})


class LoanRepaymentView(generics.CreateAPIView):
    """POST /api/loans/repayments/ – record a repayment."""
    serializer_class   = LoanRepaymentSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        repayment = serializer.save(paid_by=self.request.user)
        log_event(
            actor=self.request.user,
            event_type="LOAN_REPAYMENT",
            description=f"Repayment of KSh {repayment.amount:,} on {repayment.loan.loan_ref}",
            ip_address=_get_client_ip(self.request),
            severity="INFO",
        )
