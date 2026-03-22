"""marketing/urls.py"""
from django.urls import path
from .views import CampaignListView, CampaignCreateView, CampaignPublishView, CampaignBudgetApproveView

urlpatterns = [
    path("campaigns/",                          CampaignListView.as_view(),           name="campaign-list"),
    path("campaigns/create/",                   CampaignCreateView.as_view(),         name="campaign-create"),
    path("campaigns/<int:pk>/publish/",         CampaignPublishView.as_view(),        name="campaign-publish"),
    path("campaigns/<int:pk>/approve-budget/",  CampaignBudgetApproveView.as_view(),  name="campaign-budget"),
]
