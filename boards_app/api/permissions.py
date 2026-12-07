from rest_framework.permissions import BasePermission


class IsBoardOwnerOrMember(BasePermission):
    """
    Grants access to the owner and the members of a board.

    Used for viewing and editing a single board. This is an
    object-level permission: it is only checked once a specific
    board has been loaded (via get_object() in the detail view),
    not for list or create requests.
    """
    def has_object_permission(self, request, view, obj):
        return obj.owner_id == request.user.id or request.user in obj.members.all()


class IsBoardOwner(BasePermission):
    """
    Grants access to the owner of a board only.

    Used for actions that members must not perform, such as
    deleting the board.
    """
    def has_object_permission(self, request, view, obj):
        return obj.owner == request.user
