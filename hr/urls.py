"""hr/urls.py"""
from django.urls import path
from .views import (
    ContractListView, ContractCreateView, ContractUpdateView,
    TerminateStaffView, PayrollRunListView, PayrollRunCreateView,
)

urlpatterns = [
    path("contracts/",                  ContractListView.as_view(),     name="contract-list"),
    path("contracts/create/",           ContractCreateView.as_view(),   name="contract-create"),
    path("contracts/<int:pk>/",         ContractUpdateView.as_view(),   name="contract-update"),
    path("staff/<int:pk>/terminate/",   TerminateStaffView.as_view(),   name="staff-terminate"),
    path("payroll/",                    PayrollRunListView.as_view(),    name="payroll-list"),
    path("payroll/run/",                PayrollRunCreateView.as_view(),  name="payroll-run"),
]
