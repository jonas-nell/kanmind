from django.urls import path
from .views import AssignedToMeView

urlpatterns = [
    path('tasks/assigned-to-me/', AssignedToMeView.as_view(), name='tasks-assigned-to-me'),
]