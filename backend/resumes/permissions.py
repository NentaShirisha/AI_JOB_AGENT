from rest_framework.permissions import BasePermission


class IsResumeOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return obj.candidate.user_id == request.user.id
