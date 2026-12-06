from django.urls import path
from .views import AssignedToMeView, ReviewingTasksView

urlpatterns = [
    path('tasks/assigned-to-me/', AssignedToMeView.as_view(), name='tasks-assigned-to-me'),
    path('tasks/reviewing', ReviewingTasksView.as_view(), name='tasks-reviewing'),
]