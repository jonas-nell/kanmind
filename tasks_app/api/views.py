from rest_framework import generics

from tasks_app.models import Task
from .serializers import TaskSerializer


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
