"""it/urls.py"""
from django.urls import path
from .views import (
    DeploymentListView, DeploymentCreateView,
    DeploymentStatusUpdateView, SystemConfigListView, SystemConfigUpdateView,
)

urlpatterns = [
    path("deployments/",                    DeploymentListView.as_view(),          name="deploy-list"),
    path("deployments/create/",             DeploymentCreateView.as_view(),        name="deploy-create"),
    path("deployments/<int:pk>/status/",    DeploymentStatusUpdateView.as_view(),  name="deploy-status"),
    path("config/",                         SystemConfigListView.as_view(),        name="config-list"),
    path("config/<int:pk>/",               SystemConfigUpdateView.as_view(),      name="config-update"),
]
