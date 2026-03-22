"""accounts/urls.py"""
from django.urls import path
from .views import (
    StaffListView, StaffDetailView, MyProfileView,
    RegisterStaffView, ChangePasswordView,
)

urlpatterns = [
    path("staff/",              StaffListView.as_view(),      name="staff-list"),
    path("staff/register/",     RegisterStaffView.as_view(),  name="staff-register"),
    path("staff/<int:pk>/",     StaffDetailView.as_view(),    name="staff-detail"),
    path("me/",                 MyProfileView.as_view(),      name="my-profile"),
    path("change-password/",    ChangePasswordView.as_view(), name="change-password"),
]
