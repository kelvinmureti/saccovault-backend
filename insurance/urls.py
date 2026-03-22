"""insurance/urls.py"""
from django.urls import path
from .views import (
    PolicyListView, PolicyCreateView,
    ClaimListView, ClaimCreateView, ClaimSettleView, ClaimRejectView,
)

urlpatterns = [
    path("policies/",                PolicyListView.as_view(),   name="policy-list"),
    path("policies/create/",         PolicyCreateView.as_view(), name="policy-create"),
    path("claims/",                  ClaimListView.as_view(),    name="claim-list"),
    path("claims/create/",           ClaimCreateView.as_view(),  name="claim-create"),
    path("claims/<int:pk>/settle/",  ClaimSettleView.as_view(),  name="claim-settle"),
    path("claims/<int:pk>/reject/",  ClaimRejectView.as_view(),  name="claim-reject"),
]
