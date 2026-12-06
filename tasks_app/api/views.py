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
    serializer_class = TaskSerializer

    def get_queryset(self):
        return (
            Task.objects
            .filter(assignee=self.request.user)
            .select_related("assignee", "reviewer")
        )


class ReviewingTasksView(generics.ListAPIView):
    serializer_class = TaskSerializer

    def get_queryset(self):
        return (
            Task.objects
            .filter(reviewer=self.request.user)
            .select_related("board", "assignee", "reviewer")
        )


class TaskCreateView(CreateAPIView):
    queryset = Task.objects.all()
    serializer_class = TaskCreateSerializer

    def create(self, request, *args, **kwargs):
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
    queryset = Task.objects.select_related("board", "assignee", "reviewer")
    http_method_names = ["patch", "delete", "options"]

    def get_permissions(self):
        if self.request.method == "DELETE":
            return [IsTaskCreatorOrBoardOwner()]
        return [IsTaskBoardMember()]

    def get_serializer_class(self):
        return TaskUpdateSerializer


class TaskCommentListView(generics.ListCreateAPIView):
    serializer_class = CommentSerializer

    def get_task(self):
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
    permission_classes = [IsCommentAuthor]
    lookup_url_kwarg = "comment_id"

    def get_queryset(self):
        task = get_object_or_404(Task, pk=self.kwargs["task_id"])
        return Comment.objects.filter(task=task)