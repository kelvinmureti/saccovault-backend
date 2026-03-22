from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView
from audit.signals import log_event
from .models import LoginAttempt, User
from .permissions import IsCEO, IsHRDepartment, IsManagerOrAbove
from .serializers import (ChangePasswordSerializer, CustomTokenObtainPairSerializer,
                           RegisterStaffSerializer, UserListSerializer, UserSerializer)


def _get_client_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")


class CustomTokenObtainPairView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer
    throttle_classes = [ScopedRateThrottle]
    throttle_scope   = "login"

    def post(self, request, *args, **kwargs):
        ip    = _get_client_ip(request)
        email = request.data.get("email", "")
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            LoginAttempt.objects.create(
                email=email, ip_address=ip,
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                status="SUCCESS",
            )
            log_event(actor=None, event_type="AUTH_LOGIN",
                description=f"Login: {email}", ip_address=ip, severity="INFO")
        else:
            LoginAttempt.objects.create(
                email=email, ip_address=ip,
                user_agent=request.META.get("HTTP_USER_AGENT", ""),
                status="FAILED",
            )
            log_event(actor=None, event_type="AUTH_LOGIN_FAILED",
                description=f"Failed login: {email}", ip_address=ip, severity="WARNING")
        return response


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        try:
            token = RefreshToken(request.data.get("refresh"))
            token.blacklist()
            log_event(actor=request.user, event_type="AUTH_LOGOUT",
                description=f"{request.user.email} logged out",
                ip_address=_get_client_ip(request), severity="INFO")
            return Response({"detail": "Successfully logged out."})
        except Exception:
            return Response({"detail": "Invalid token."}, status=status.HTTP_400_BAD_REQUEST)


class RegisterStaffView(generics.CreateAPIView):
    serializer_class   = RegisterStaffSerializer
    permission_classes = [IsAuthenticated, IsManagerOrAbove, IsHRDepartment]

    def perform_create(self, serializer):
        user = serializer.save()
        log_event(actor=self.request.user, event_type="STAFF_CREATED",
            description=f"New staff: {user.email}",
            ip_address=_get_client_ip(self.request), severity="INFO")


class StaffListView(generics.ListAPIView):
    serializer_class   = UserListSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = User.objects.select_related("profile").filter(is_active=True)

        params = self.request.query_params
        if email := params.get("email"):
            qs = qs.filter(email__icontains=email)
        if dept := params.get("department"):
            qs = qs.filter(profile__department=dept.upper())
        if search := params.get("search"):
            qs = qs.filter(
                email__icontains=search
            ) | qs.filter(
                first_name__icontains=search
            ) | qs.filter(
                last_name__icontains=search
            ) | qs.filter(
                profile__staff_id__icontains=search
            )

        user = self.request.user
        if not user.is_executive() and not hasattr(user, '_bypass_dept_filter'):
            pass

        return qs.order_by("last_name", "first_name")


class StaffDetailView(generics.RetrieveUpdateAPIView):
    serializer_class   = UserSerializer
    permission_classes = [IsAuthenticated]
    queryset           = User.objects.select_related("profile").all()


class MyProfileView(generics.RetrieveUpdateAPIView):
    serializer_class   = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = request.user
        if not user.check_password(serializer.validated_data["old_password"]):
            return Response({"old_password": "Incorrect password."},
                            status=status.HTTP_400_BAD_REQUEST)
        user.set_password(serializer.validated_data["new_password"])
        user.save()
        log_event(actor=user, event_type="PASSWORD_CHANGED",
            description=f"Password changed: {user.email}",
            ip_address=_get_client_ip(request), severity="INFO")
        return Response({"detail": "Password changed successfully."})
