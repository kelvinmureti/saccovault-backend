"""
it/views.py
───────────
  Deploy to staging    → Any IT engineer
  Deploy to production → IT Manager+ or Executive
  System config        → CEO + IT Admin (CanAccessDatabaseConfig)
"""
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import (
    IsITDepartment, IsManagerOrAbove,
    CanDeployToProduction, CanAccessDatabaseConfig,
)
from accounts.views import _get_client_ip
from audit.signals import log_event
from .models import Deployment, DeploymentEnvironment, DeploymentStatus, SystemConfig
from .serializers import (
    DeploymentSerializer, DeploymentCreateSerializer, SystemConfigSerializer
)


class DeploymentListView(generics.ListAPIView):
    """GET /api/it/deployments/"""
    serializer_class   = DeploymentSerializer
    permission_classes = [IsAuthenticated, IsITDepartment]
    queryset           = Deployment.objects.select_related("deployed_by").all()


class DeploymentCreateView(APIView):
    """
    POST /api/it/deployments/
    Staging  → any IT staff
    Production → IT Manager+ or Executive (CanDeployToProduction)
    """
    permission_classes = [IsAuthenticated, IsITDepartment]

    def post(self, request):
        serializer = DeploymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        environment = serializer.validated_data.get("environment")

        # Extra gate for production deployments
        if environment == DeploymentEnvironment.PRODUCTION:
            perm = CanDeployToProduction()
            if not perm.has_permission(request, self):
                return Response(
                    {"detail": perm.message},
                    status=status.HTTP_403_FORBIDDEN,
                )

        deployment = serializer.save(
            deployed_by=request.user,
            status=DeploymentStatus.RUNNING,
        )

        severity = "WARNING" if environment == DeploymentEnvironment.PRODUCTION else "INFO"
        log_event(
            actor=request.user,
            event_type="DEPLOYMENT",
            description=(
                f"v{deployment.version} deployed to {environment} "
                f"by {request.user.get_full_name()}"
            ),
            ip_address=_get_client_ip(request),
            severity=severity,
            metadata={
                "version": deployment.version,
                "environment": environment,
                "deployer_role": request.user.role,
            },
        )
        return Response(DeploymentSerializer(deployment).data, status=status.HTTP_201_CREATED)


class DeploymentStatusUpdateView(APIView):
    """PATCH /api/it/deployments/<pk>/status/ – mark deploy success/failed."""
    permission_classes = [IsAuthenticated, IsITDepartment]

    def patch(self, request, pk):
        try:
            deployment = Deployment.objects.get(pk=pk)
        except Deployment.DoesNotExist:
            return Response({"detail": "Deployment not found."}, status=status.HTTP_404_NOT_FOUND)

        new_status = request.data.get("status", "").upper()
        valid = [DeploymentStatus.SUCCESS, DeploymentStatus.FAILED, DeploymentStatus.ROLLED_BACK]
        if new_status not in valid:
            return Response(
                {"detail": f"Status must be one of: {', '.join(valid)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        deployment.status = new_status
        deployment.save()

        log_event(
            actor=request.user,
            event_type=f"DEPLOYMENT_{new_status}",
            description=f"v{deployment.version} on {deployment.environment}: {new_status}",
            ip_address=_get_client_ip(request),
            severity="CRITICAL" if new_status == DeploymentStatus.FAILED else "INFO",
        )
        return Response(DeploymentSerializer(deployment).data)


# ── System Config ─────────────────────────────────────────────────────────────

class SystemConfigListView(generics.ListAPIView):
    """GET /api/it/config/ – CEO + IT Admin only."""
    serializer_class   = SystemConfigSerializer
    permission_classes = [IsAuthenticated, CanAccessDatabaseConfig]
    queryset           = SystemConfig.objects.select_related("updated_by").all()


class SystemConfigUpdateView(generics.UpdateAPIView):
    """PATCH /api/it/config/<pk>/ – CEO + IT Admin only."""
    serializer_class   = SystemConfigSerializer
    permission_classes = [IsAuthenticated, CanAccessDatabaseConfig]
    queryset           = SystemConfig.objects.all()

    def perform_update(self, serializer):
        config = serializer.save(updated_by=self.request.user)
        log_event(
            actor=self.request.user,
            event_type="SYSTEM_CONFIG_CHANGED",
            description=f"Config key '{config.key}' updated by {self.request.user.get_full_name()}",
            ip_address=_get_client_ip(self.request),
            severity="WARNING",
            metadata={"key": config.key},
        )
