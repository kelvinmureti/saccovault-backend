from django.utils import timezone
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from accounts.permissions import IsManagerOrAbove
from accounts.views import _get_client_ip
from audit.signals import log_event
from .models import Transaction
from .serializers import TransactionSerializer, TransactionCreateSerializer

LARGE_TXN_THRESHOLD = 50_000


class TransactionListView(generics.ListAPIView):
    serializer_class   = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs     = Transaction.objects.select_related("member", "initiated_by").all()
        params = self.request.query_params

        if member_id := params.get("member"):
            qs = qs.filter(member__id=member_id)
        if status_filter := params.get("status"):
            qs = qs.filter(status=status_filter.upper())
        if flagged := params.get("flagged"):
            qs = qs.filter(is_flagged=flagged.lower() == "true")
        if txn_type := params.get("txn_type"):
            qs = qs.filter(txn_type=txn_type.upper())

        return qs


class TransactionCreateView(generics.CreateAPIView):
    serializer_class   = TransactionCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        ip     = _get_client_ip(self.request)
        amount = serializer.validated_data.get("amount", 0)

        is_flagged  = amount >= LARGE_TXN_THRESHOLD
        flag_reason = f"Large transaction KSh {amount:,}" if is_flagged else ""

        txn = serializer.save(
            initiated_by=self.request.user,
            ip_address=ip,
            device_info=self.request.META.get("HTTP_USER_AGENT", ""),
            is_flagged=is_flagged,
            flag_reason=flag_reason,
            status="PENDING",
        )

        log_event(
            actor=self.request.user,
            event_type="TRANSACTION_CREATED",
            description=f"Transaction {txn.txn_ref} KSh {amount:,} {'[FLAGGED]' if is_flagged else ''}",
            ip_address=ip,
            severity="WARNING" if is_flagged else "INFO",
            metadata={"txn_ref": txn.txn_ref, "amount": str(amount), "flagged": is_flagged},
        )


class TransactionPostView(APIView):
    permission_classes = [IsAuthenticated, IsManagerOrAbove]

    def patch(self, request, txn_ref):
        try:
            txn = Transaction.objects.get(txn_ref=txn_ref, status="PENDING")
        except Transaction.DoesNotExist:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)

        txn.status    = "POSTED"
        txn.posted_at = timezone.now()
        txn.save()

        log_event(
            actor=request.user,
            event_type="TRANSACTION_POSTED",
            description=f"{txn.txn_ref} posted",
            ip_address=_get_client_ip(request),
            severity="INFO",
        )
        return Response(TransactionSerializer(txn).data)
