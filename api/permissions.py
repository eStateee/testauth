from rest_framework.permissions import BasePermission
from accounts.models import AccessRoleRule


class CustomRBACPermission(BasePermission):
    def has_permission(self, request, view):
        # We need this to pass for unauthenticated if we have views like Register/Login that don't need auth?
        # Typically, register/login have permission_classes=[AllowAny] so this won't be called.
        if not request.user or not request.user.is_authenticated:
            return False

        codename = getattr(view, "business_element_codename", None)
        if not codename:
            return False

        if not request.user.role:
            return False

        try:
            rule = AccessRoleRule.objects.get(
                role=request.user.role, element__codename=codename
            )
        except AccessRoleRule.DoesNotExist:
            return False

        if request.method == "POST":
            return rule.create_permission
        elif request.method in ["GET", "HEAD", "OPTIONS"]:
            return rule.read_all_permission or rule.read_permission
        elif request.method in ["PUT", "PATCH"]:
            return rule.update_all_permission or rule.update_permission
        elif request.method == "DELETE":
            return rule.delete_all_permission or rule.delete_permission

        return False

    def has_object_permission(self, request, view, obj):
        codename = getattr(view, "business_element_codename", None)
        if not codename or not request.user.role:
            return False

        try:
            rule = AccessRoleRule.objects.get(
                role=request.user.role, element__codename=codename
            )
        except AccessRoleRule.DoesNotExist:
            return False

        if isinstance(obj, dict):
            is_owner = obj.get("owner_id") == request.user.id
        else:
            # Handle DB models
            if codename == "users":
                # special case for users modifying themselves
                is_owner = obj.id == request.user.id
            else:
                is_owner = (
                    getattr(obj, "owner_id", getattr(obj, "user_id", None))
                    == request.user.id
                )

        if request.method in ["GET", "HEAD", "OPTIONS"]:
            return rule.read_all_permission or (rule.read_permission and is_owner)
        elif request.method in ["PUT", "PATCH"]:
            return rule.update_all_permission or (rule.update_permission and is_owner)
        elif request.method == "DELETE":
            return rule.delete_all_permission or (rule.delete_permission and is_owner)

        return False
