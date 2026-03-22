"""
marketing/views.py
──────────────────
  Create campaigns  → Any Marketing employee
  Publish content   → Marketing Manager+
  Approve budget    → Deputy CEO+
"""
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    IsMarketingDepartment, IsManagerOrAbove, IsDeputyCEOOrAbove,
)
from accounts.views import _get_client_ip
from audit.signals import log_event
from .models import Campaign, CampaignStatus
from .serializers import CampaignSerializer, CampaignCreateSerializer


class CampaignListView(generics.ListAPIView):
    """GET /api/marketing/campaigns/"""
    serializer_class   = CampaignSerializer
    permission_classes = [IsAuthenticated, IsMarketingDepartment]

    def get_queryset(self):
        qs = Campaign.objects.select_related(
            "created_by", "published_by", "budget_approved_by"
        ).all()
        if status_filter := self.request.query_params.get("status"):
            qs = qs.filter(status=status_filter.upper())
        return qs


class CampaignCreateView(generics.CreateAPIView):
    """POST /api/marketing/campaigns/ – any Marketing employee."""
    serializer_class   = CampaignCreateSerializer
    permission_classes = [IsAuthenticated, IsMarketingDepartment]

    def perform_create(self, serializer):
        campaign = serializer.save(
            created_by=self.request.user,
            status=CampaignStatus.DRAFT,
        )
        log_event(
            actor=self.request.user,
            event_type="CAMPAIGN_CREATED",
            description=f"Campaign '{campaign.title}' created",
            ip_address=_get_client_ip(self.request),
            severity="INFO",
        )


class CampaignPublishView(APIView):
    """
    PATCH /api/marketing/campaigns/<pk>/publish/
    Marketing Manager+ only.
    """
    permission_classes = [IsAuthenticated, IsMarketingDepartment, IsManagerOrAbove]

    def patch(self, request, pk):
        try:
            campaign = Campaign.objects.get(pk=pk, status=CampaignStatus.DRAFT)
        except Campaign.DoesNotExist:
            return Response(
                {"detail": "Campaign not found or not in draft state."},
                status=status.HTTP_404_NOT_FOUND,
            )

        campaign.status       = CampaignStatus.PUBLISHED
        campaign.published_by = request.user
        campaign.save()

        log_event(
            actor=request.user,
            event_type="CAMPAIGN_PUBLISHED",
            description=f"Campaign '{campaign.title}' published by {request.user.get_full_name()}",
            ip_address=_get_client_ip(request),
            severity="INFO",
        )
        return Response(CampaignSerializer(campaign).data)


class CampaignBudgetApproveView(APIView):
    """
    PATCH /api/marketing/campaigns/<pk>/approve-budget/
    Deputy CEO or above only.
    """
    permission_classes = [IsAuthenticated, IsDeputyCEOOrAbove]

    def patch(self, request, pk):
        try:
            campaign = Campaign.objects.get(pk=pk)
        except Campaign.DoesNotExist:
            return Response({"detail": "Campaign not found."}, status=status.HTTP_404_NOT_FOUND)

        campaign.budget_approved_by = request.user
        campaign.save(update_fields=["budget_approved_by"])

        log_event(
            actor=request.user,
            event_type="BUDGET_APPROVED",
            description=(
                f"Budget KSh {campaign.budget:,} approved for campaign "
                f"'{campaign.title}' by {request.user.get_full_name()}"
            ),
            ip_address=_get_client_ip(request),
            severity="INFO",
            metadata={"campaign_id": campaign.pk, "budget": str(campaign.budget)},
        )
        return Response(CampaignSerializer(campaign).data)
