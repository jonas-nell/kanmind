from rest_framework import generics, status
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import CreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.response import Response

from tasks_app.models import Task
from boards_app.models import Board
from .serializers import TaskSerializer, TaskCreateSerializer, TaskUpdateSerializer
from .permissions import IsTaskBoardMember, IsTaskCreatorOrBoardOwner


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