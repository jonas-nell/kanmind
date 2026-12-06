from django.urls import path
from .views import AssignedToMeView, ReviewingTasksView, TaskCreateView, TaskDetailView

urlpatterns = [
    path('tasks/assigned-to-me/', AssignedToMeView.as_view(), name='tasks-assigned-to-me'),
    path('tasks/reviewing', ReviewingTasksView.as_view(), name='tasks-reviewing'),
    path('tasks/', TaskCreateView.as_view(), name='task-create'),
    path('tasks/<int:pk>/', TaskDetailView.as_view(), name='task-detail'),
]