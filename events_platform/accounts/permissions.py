from rest_framework import permissions


class IsFacilitator(permissions.BasePermission):
    message = 'Only facilitators can perform this action.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        try:
            return request.user.profile.role == 'Facilitator'
        except:
            return False


class IsSeeker(permissions.BasePermission):
    message = 'Only seekers can perform this action.'

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        try:
            return request.user.profile.role == 'Seeker'
        except:
            return False


class IsOwnerOrReadOnly(permissions.BasePermission):
    message = 'You can only edit your own content.'

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.created_by == request.user
