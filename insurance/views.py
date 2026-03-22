"""
insurance/views.py
──────────────────
Insurance policy and claims management.
CanSettleInsuranceClaim enforces the KSh 50K manager limit server-side.
"""
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    IsInsuranceDepartment, IsManagerOrAbove, CanSettleInsuranceClaim,
)
from accounts.views import _get_client_ip
from audit.signals import log_event
from .models import InsuranceClaim, InsurancePolicy, ClaimStatus
from .serializers import (
    InsurancePolicySerializer, InsurancePolicyCreateSerializer,
    InsuranceClaimSerializer, InsuranceClaimCreateSerializer,
)


# ── Policies ──────────────────────────────────────────────────────────────────

class PolicyListView(generics.ListAPIView):
    """GET /api/insurance/policies/"""
    serializer_class   = InsurancePolicySerializer
    permission_classes = [IsAuthenticated, IsInsuranceDepartment]

    def get_queryset(self):
        qs = InsurancePolicy.objects.select_related("member", "created_by").all()
        if status_filter := self.request.query_params.get("status"):
            qs = qs.filter(status=status_filter.upper())
        return qs


class PolicyCreateView(generics.CreateAPIView):
    """POST /api/insurance/policies/"""
    serializer_class   = InsurancePolicyCreateSerializer
    permission_classes = [IsAuthenticated, IsInsuranceDepartment]

    def perform_create(self, serializer):
        policy = serializer.save(created_by=self.request.user)
        # Auto-generate policy_ref
        policy.policy_ref = f"POL-{str(policy.pk).zfill(5)}"
        policy.save(update_fields=["policy_ref"])

        log_event(
            actor=self.request.user,
            event_type="POLICY_CREATED",
            description=f"Policy {policy.policy_ref} created for {policy.member.get_full_name()}",
            ip_address=_get_client_ip(self.request),
            severity="INFO",
            metadata={"policy_ref": policy.policy_ref, "cover": str(policy.cover_amount)},
        )


# ── Claims ────────────────────────────────────────────────────────────────────

class ClaimListView(generics.ListAPIView):
    """GET /api/insurance/claims/"""
    serializer_class   = InsuranceClaimSerializer
    permission_classes = [IsAuthenticated, IsInsuranceDepartment]

    def get_queryset(self):
        qs = InsuranceClaim.objects.select_related(
            "policy", "policy__member", "settled_by", "created_by"
        ).all()
        if status_filter := self.request.query_params.get("status"):
            qs = qs.filter(status=status_filter.upper())
        return qs


class ClaimCreateView(generics.CreateAPIView):
    """POST /api/insurance/claims/ – file a new claim."""
    serializer_class   = InsuranceClaimCreateSerializer
    permission_classes = [IsAuthenticated, IsInsuranceDepartment]

    def perform_create(self, serializer):
        claim = serializer.save(created_by=self.request.user)
        claim.claim_ref = f"CLM-{str(claim.pk).zfill(5)}"
        claim.save(update_fields=["claim_ref"])

        log_event(
            actor=self.request.user,
            event_type="CLAIM_FILED",
            description=f"Claim {claim.claim_ref} filed – KSh {claim.amount:,}",
            ip_address=_get_client_ip(self.request),
            severity="INFO",
            metadata={"claim_ref": claim.claim_ref, "amount": str(claim.amount)},
        )


class ClaimSettleView(APIView):
    """
    PATCH /api/insurance/claims/<pk>/settle/
    CanSettleInsuranceClaim enforces the KSh 50K threshold:
      < 50K  → Insurance Manager+
      ≥ 50K  → Deputy CEO+
    """
    permission_classes = [IsAuthenticated, IsInsuranceDepartment, CanSettleInsuranceClaim]

    def patch(self, request, pk):
        try:
            claim = InsuranceClaim.objects.select_related("policy__member").get(
                pk=pk, status__in=[ClaimStatus.OPEN, ClaimStatus.REVIEW]
            )
        except InsuranceClaim.DoesNotExist:
            return Response(
                {"detail": "Claim not found or already processed."},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Server-side object-level permission check
        self.check_object_permissions(request, claim)

        claim.status     = ClaimStatus.SETTLED
        claim.settled_by = request.user
        claim.save()

        log_event(
            actor=request.user,
            event_type="CLAIM_SETTLED",
            description=(
                f"Claim {claim.claim_ref} settled by {request.user.get_full_name()} "
                f"– KSh {claim.amount:,}"
            ),
            ip_address=_get_client_ip(request),
            severity="INFO",
            metadata={
                "claim_ref": claim.claim_ref,
                "amount": str(claim.amount),
                "settler_role": request.user.role,
            },
        )
        return Response(InsuranceClaimSerializer(claim).data)


class ClaimRejectView(APIView):
    """PATCH /api/insurance/claims/<pk>/reject/"""
    permission_classes = [IsAuthenticated, IsManagerOrAbove, IsInsuranceDepartment]

    def patch(self, request, pk):
        try:
            claim = InsuranceClaim.objects.get(
                pk=pk, status__in=[ClaimStatus.OPEN, ClaimStatus.REVIEW]
            )
        except InsuranceClaim.DoesNotExist:
            return Response({"detail": "Claim not found."}, status=status.HTTP_404_NOT_FOUND)

        claim.status = ClaimStatus.REJECTED
        claim.save()

        log_event(
            actor=request.user,
            event_type="CLAIM_REJECTED",
            description=f"Claim {claim.claim_ref} rejected by {request.user.get_full_name()}",
            ip_address=_get_client_ip(request),
            severity="WARNING",
            metadata={"claim_ref": claim.claim_ref},
        )
        return Response({"detail": "Claim rejected."})
