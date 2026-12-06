from django.db.models import Q
from rest_framework import generics, status
from rest_framework.response import Response

from boards_app.models import Board
from .serializers import BoardListSerializer, BoardCreateSerializer


class BoardListView(generics.ListCreateAPIView):
    def get_queryset(self):
        user = self.request.user
        return Board.objects.filter(
            Q(owner=user) | Q(members=user)
        ).distinct()

    def get_serializer_class(self):
        if self.request.method == "POST":
            return BoardCreateSerializer
        return BoardListSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        board = Board.objects.create(
            title=serializer.validated_data["title"],
            owner=request.user,
        )
        members = set(serializer.validated_data["members"])
        members.add(request.user)
        board.members.set(members)

        return Response(
            BoardListSerializer(board).data,
            status=status.HTTP_201_CREATED,
        )
