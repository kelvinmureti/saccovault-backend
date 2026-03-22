"""transactions/urls.py"""
from django.urls import path
from .views import TransactionListView, TransactionCreateView, TransactionPostView

urlpatterns = [
    path("",                         TransactionListView.as_view(),   name="txn-list"),
    path("create/",                  TransactionCreateView.as_view(), name="txn-create"),
    path("<str:txn_ref>/post/",      TransactionPostView.as_view(),   name="txn-post"),
]
