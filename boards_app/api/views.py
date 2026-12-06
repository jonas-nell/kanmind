from django.db.models import Q
from rest_framework import generics

from boards_app.models import Board
from .serializers import BoardListSerializer


class BoardListView(generics.ListAPIView):
    serializer_class = BoardListSerializer

    def get_queryset(self):
        user = self.request.user
        return Board.objects.filter(
            Q(owner=user) | Q(members=user)
        ).distinct()
