"""
accounts/permissions.py
───────────────────────
All custom DRF BasePermission classes for SaccoVault RBAC.

Hierarchy (highest → lowest):
  CEO  >  Deputy CEO  >  Manager  >  Employee

Usage in any view:
  permission_classes = [IsAuthenticated, IsCEO]
  permission_classes = [IsAuthenticated, IsManagerOrAbove]
  permission_classes = [IsAuthenticated, IsDepartment(Department.LOANS)]
"""
from rest_framework.permissions import BasePermission
from accounts.models import Role, Department

LOAN_MANAGER_THRESHOLD    = 100_000   # KSh – Manager can approve below this
LOAN_DEPUTY_CEO_THRESHOLD = 500_000   # KSh – Deputy CEO approves below this
INSURANCE_MANAGER_LIMIT   = 50_000    # KSh – Manager can settle below this


# ─────────────────────────────────────────────────────────────────────────────
# Role-based permissions
# ─────────────────────────────────────────────────────────────────────────────

class IsCEO(BasePermission):
    """Only the CEO can access this endpoint."""
    message = "Access restricted to the CEO."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role == Role.CEO
        )


class IsDeputyCEOOrAbove(BasePermission):
    """Deputy CEO and CEO."""
    message = "Access restricted to Deputy CEO or above."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.has_min_role(Role.DEPUTY_CEO)
        )


class IsManagerOrAbove(BasePermission):
    """Manager, Deputy CEO, or CEO."""
    message = "Access restricted to Manager or above."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.has_min_role(Role.MANAGER)
        )


class IsEmployee(BasePermission):
    """Any authenticated staff member (Employee or above)."""
    message = "Staff access required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.role is not None
        )


class IsExecutive(BasePermission):
    """CEO or Deputy CEO (Executive dept)."""
    message = "Executive access required."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.department == Department.EXECUTIVE
        )


# ─────────────────────────────────────────────────────────────────────────────
# Department-scoped permissions
# ─────────────────────────────────────────────────────────────────────────────

class IsDepartment(BasePermission):
    """
    Factory permission – restricts access to a specific department
    OR to Executive staff (who can always view cross-dept data).

    Usage:
        class MyView(APIView):
            permission_classes = [IsAuthenticated, IsDepartment.for_dept(Department.LOANS)]
    """
    message = "You do not belong to the required department."

    def __init__(self, department: str | None = None):
        self.required_department = department

    @classmethod
    def for_dept(cls, department: str):
        instance = cls(department)
        return instance

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        # Executives can access any department
        if request.user.department == Department.EXECUTIVE:
            return True
        return request.user.department == self.required_department


class IsHRDepartment(IsDepartment):
    def __init__(self):
        super().__init__(Department.HR)


class IsLoansDepartment(IsDepartment):
    def __init__(self):
        super().__init__(Department.LOANS)


class IsMarketingDepartment(IsDepartment):
    def __init__(self):
        super().__init__(Department.MARKETING)


class IsInsuranceDepartment(IsDepartment):
    def __init__(self):
        super().__init__(Department.INSURANCE)


class IsITDepartment(IsDepartment):
    def __init__(self):
        super().__init__(Department.IT)


# ─────────────────────────────────────────────────────────────────────────────
# Object-level permissions (used in has_object_permission)
# ─────────────────────────────────────────────────────────────────────────────

class CanApproveLoan(BasePermission):
    """
    Threshold-based loan approval:
      < 100K   → Manager+ in Loans dept
      < 500K   → Deputy CEO+
      ≥ 500K   → CEO only

    This is enforced SERVER-SIDE, not just in the UI.
    """
    message = "Your role is not authorised to approve a loan of this amount."

    def has_object_permission(self, request, view, obj):
        user = request.user
        amount = getattr(obj, "amount", 0)

        # Must be in Loans dept or Executive to approve at all
        if user.department not in (Department.LOANS, Department.EXECUTIVE):
            return False

        if amount < LOAN_MANAGER_THRESHOLD:
            return user.has_min_role(Role.MANAGER)
        elif amount < LOAN_DEPUTY_CEO_THRESHOLD:
            return user.has_min_role(Role.DEPUTY_CEO)
        else:
            return user.role == Role.CEO


class CanSettleInsuranceClaim(BasePermission):
    """
    Insurance claim settlement:
      < 50K  → Insurance Manager+
      ≥ 50K  → Deputy CEO+
    """
    message = "Your role is not authorised to settle a claim of this amount."

    def has_object_permission(self, request, view, obj):
        user = request.user
        amount = getattr(obj, "amount", 0)

        if user.department not in (Department.INSURANCE, Department.EXECUTIVE):
            return False

        if amount < INSURANCE_MANAGER_LIMIT:
            return user.has_min_role(Role.MANAGER)
        return user.has_min_role(Role.DEPUTY_CEO)


class CanManageStaff(BasePermission):
    """
    HR staff management:
      Hire / terminate  → CEO only
      Edit contracts    → HR Manager+
      View records      → Any HR staff or Executive
    """
    message = "Insufficient privileges for this staff action."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if user.department not in (Department.HR, Department.EXECUTIVE):
            return False
        return True

    def has_object_permission(self, request, view, obj):
        from rest_framework.request import Request
        user = request.user
        action = getattr(view, "action", None) or request.method

        if action in ("destroy", "terminate"):   # fire/terminate
            return user.role == Role.CEO
        if action in ("update", "partial_update", "edit_contract"):
            return user.has_min_role(Role.MANAGER)
        return True  # read


class CanDeployToProduction(BasePermission):
    """Only IT Manager (or IT Admin equivalent) can deploy to production."""
    message = "Production deployments require IT Manager or above."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        # IT Manager, or any Executive, can deploy
        if user.department == Department.IT and user.has_min_role(Role.MANAGER):
            return True
        return user.department == Department.EXECUTIVE and user.has_min_role(Role.DEPUTY_CEO)


class CanAccessDatabaseConfig(BasePermission):
    """DB root / system config – CEO + IT Admin only."""
    message = "Database access is restricted to CEO and IT Admin."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        if user.role == Role.CEO:
            return True
        # IT Admin is represented as Manager in IT dept
        return user.department == Department.IT and user.has_min_role(Role.MANAGER)


class CanRunPayroll(BasePermission):
    """Payroll execution: Deputy CEO or above."""
    message = "Payroll execution requires Deputy CEO level or above."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.has_min_role(Role.DEPUTY_CEO)
        )


class CanViewAuditLogs(BasePermission):
    """
    Full audit log access: CEO only.
    Department-level audit (own dept): Manager+
    """
    message = "Insufficient privileges to view audit logs."

    def has_permission(self, request, view):
        user = request.user
        if not user.is_authenticated:
            return False
        return user.has_min_role(Role.MANAGER)

    def has_object_permission(self, request, view, obj):
        user = request.user
        if user.role == Role.CEO:
            return True   # CEO sees everything
        # Manager sees only their own department's logs
        return obj.department == user.department


class IsOwnerOrManagerAbove(BasePermission):
    """
    Used on personal records (e.g. own loan application, own profile).
    The record owner OR a Manager+ can access it.
    """
    message = "You do not have permission to access this record."

    def has_object_permission(self, request, view, obj):
        user = request.user
        owner = getattr(obj, "created_by", None) or getattr(obj, "user", None)
        if owner == user:
            return True
        return user.has_min_role(Role.MANAGER)
