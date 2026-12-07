from rest_framework.permissions import BasePermission


class IsTaskBoardMember(BasePermission):
    """
    Grants access to the owner and the members of the task's board.

    Object-level permission: obj is a Task. Used for editing a task and
    for reading and writing its comments. The board is looked up via
    the task, so tasks never need their own member list.
    """

    def has_object_permission(self, request, view, obj):
        board = obj.board
        return board.owner == request.user or board.members.filter(id=request.user.id).exists()


class IsTaskCreatorOrBoardOwner(BasePermission):
    """
    Grants access to the creator of the task and the owner of its board.

    Used for deleting a task. Ordinary members can edit a task but
    not delete it.
    """
    def has_object_permission(self, request, view, obj):
        return request.user == obj.created_by or request.user == obj.board.owner

class IsCommentAuthor(BasePermission):
    """
    Grants access to the author of a comment only.

    Used for deleting a comment. obj is a Comment.
    """

    def has_object_permission(self, request, view, obj):
        return obj.author == request.user