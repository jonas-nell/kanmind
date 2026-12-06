from rest_framework.permissions import BasePermission


class IsTaskBoardMember(BasePermission):

    def has_object_permission(self, request, view, obj):
        board = obj.board
        return board.owner == request.user or board.members.filter(id=request.user.id).exists()


class IsTaskCreatorOrBoardOwner(BasePermission):
    def has_object_permission(self, request, view, obj):
        return request.user == obj.created_by or request.user == obj.board.owner

class IsCommentAuthor(BasePermission):

    def has_object_permission(self, request, view, obj):
        return obj.author == request.user