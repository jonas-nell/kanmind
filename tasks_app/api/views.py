from rest_framework import generics, status
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import CreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response

from tasks_app.models import Task, Comment
from boards_app.models import Board
from .serializers import TaskSerializer, TaskCreateSerializer, TaskUpdateSerializer, CommentSerializer
from .permissions import IsTaskBoardMember, IsTaskCreatorOrBoardOwner, IsCommentAuthor


class AssignedToMeView(generics.ListAPIView):
    """GET: list all tasks where the current user is the assignee."""
    serializer_class = TaskSerializer

    def get_queryset(self):
        return (
            Task.objects
            .filter(assignee=self.request.user)
            .select_related("assignee", "reviewer")
        )


class ReviewingTasksView(generics.ListAPIView):
    """GET: list all tasks where the current user is the reviewer."""
    serializer_class = TaskSerializer

    def get_queryset(self):
        return (
            Task.objects
            .filter(reviewer=self.request.user)
            .select_related("board", "assignee", "reviewer")
        )


class TaskCreateView(CreateAPIView):
    """
    POST: create a task on a board.

    The board ID is sent in the request body ("board"). Only members of
    that board may create tasks on it.
    """
    queryset = Task.objects.all()
    serializer_class = TaskCreateSerializer

    def create(self, request, *args, **kwargs):
        """
        Validate the board, check membership, then create the task.

        create() is overridden because the board comes from the request
        body and not from the URL, and because the response uses a
        different serializer (TaskSerializer) than the input.
        """
        board_id = request.data.get("board")
        if board_id is None:
            raise ValidationError({"board": "This field is required."})
        try:
            # 404 if it doesn't exist
            board = get_object_or_404(Board, pk=board_id)
        except (ValueError, TypeError):
            raise ValidationError({"board": "Invalid board id."})

        if not board.members.filter(pk=request.user.pk).exists():
            raise PermissionDenied("You must be a member of this board.")

        serializer = self.get_serializer(
            data=request.data, context={"request": request, "board": board}
        )
        serializer.is_valid(raise_exception=True)
        task = serializer.save(board=board, created_by=request.user)

        return Response(TaskSerializer(task).data, status=status.HTTP_201_CREATED)


class TaskDetailView(RetrieveUpdateDestroyAPIView):
    """
    PATCH: update a task (board members only).
    DELETE: delete a task (task creator or board owner only).
    """
    queryset = Task.objects.select_related("board", "assignee", "reviewer")
    http_method_names = ["patch", "delete", "options"]

    def get_permissions(self):
        """Deleting has stricter rules than editing, see permissions.py."""
        if self.request.method == "DELETE":
            return [IsTaskCreatorOrBoardOwner()]
        return [IsTaskBoardMember()]

    def get_serializer_class(self):
        return TaskUpdateSerializer


class TaskCommentListView(generics.ListCreateAPIView):
    """
    GET: list the comments of a task, oldest first.
    POST: add a comment to the task as the current user.
    """
    serializer_class = CommentSerializer

    def get_task(self):
        """
        Load the task from the URL and check access to it.

        Used by both GET and POST, so the access rules are the same
        for reading and writing comments.
        """
        task = get_object_or_404(Task, pk=self.kwargs["task_id"])   # 404
        self.check_object_permissions(self.request, task)           # 403
        return task

    def get_permissions(self):
        return [IsTaskBoardMember()]

    def get_queryset(self):
        task = self.get_task()
        return task.comments.select_related("author").order_by("created_at")

    def perform_create(self, serializer):
        serializer.save(task=self.get_task(), author=self.request.user)

class TaskCommentDetailView(generics.DestroyAPIView):
    """DELETE: delete a comment (its author only)."""
    permission_classes = [IsCommentAuthor]
    lookup_url_kwarg = "comment_id"

    def get_queryset(self):
        """Only comments of the task in the URL can be found."""
        task = get_object_or_404(Task, pk=self.kwargs["task_id"])
        return Comment.objects.filter(task=task)