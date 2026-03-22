"""loans/urls.py"""
from django.urls import path
from .views import (
    LoanListView, LoanCreateView,
    LoanApproveView, LoanRejectView, LoanRepaymentView,
)

urlpatterns = [
    path("",                        LoanListView.as_view(),      name="loan-list"),
    path("apply/",                  LoanCreateView.as_view(),    name="loan-apply"),
    path("<int:pk>/approve/",       LoanApproveView.as_view(),   name="loan-approve"),
    path("<int:pk>/reject/",        LoanRejectView.as_view(),    name="loan-reject"),
    path("repayments/",             LoanRepaymentView.as_view(), name="loan-repayment"),
]
