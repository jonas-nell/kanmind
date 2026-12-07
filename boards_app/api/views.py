from django.db.models import Q, Prefetch
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from rest_framework.views import APIView

from boards_app.models import Board
from tasks_app.models import Task
from .serializers import BoardListSerializer, BoardCreateSerializer, BoardDetailSerializer, BoardUpdateSerializer, UserMiniSerializer
from .permissions import IsBoardOwnerOrMember, IsBoardOwner

User = get_user_model()


class BoardListView(generics.ListCreateAPIView):
    """
    GET: list all boards the current user owns or is a member of.
    POST: create a new board.
    """
    def get_queryset(self):
        """Return every board the current user owns or is a member of."""
        user = self.request.user
        return Board.objects.filter(
            Q(owner=user) | Q(members=user)
        ).distinct()

    def get_serializer_class(self):
        """Use a different serializer for creating than for listing."""
        if self.request.method == "POST":
            return BoardCreateSerializer
        return BoardListSerializer

    def create(self, request, *args, **kwargs):
        """
        Create a board for the current user and return it in list format.

        create() is overridden because the input (BoardCreateSerializer)
        and the output (BoardListSerializer) use different serializers,
        and the owner has to be set from the request.
        """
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


class BoardDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET: board with its members and tasks.
    PATCH: update the title and/or the members.
    DELETE: delete the board (owner only).
    """
    lookup_url_kwarg = "board_id"
    http_method_names = ["get", "patch", "delete", "head", "options"]
    queryset = Board.objects.prefetch_related(
        "members",
        Prefetch(
            "tasks",
            queryset=Task.objects.select_related(
                "assignee", "reviewer").prefetch_related("comments"),
        ),
    )

    def get_serializer_class(self):
        """Use the update serializer for PATCH, the detail one otherwise."""
        if self.request.method == "PATCH":
            return BoardUpdateSerializer
        return BoardDetailSerializer

    def get_permissions(self):
        """
        Only the owner may delete a board.

        Everything else (viewing, editing) is open to the owner and
        the members. The object-level checks are in permissions.py.
        """
        if self.request.method == "DELETE":
            return [IsAuthenticated(), IsBoardOwner()]
        return [IsAuthenticated(), IsBoardOwnerOrMember()]


class EmailCheckView(APIView):
    """
    GET: look up a user by email, e.g. to add them as a board member.

    Expects the query parameter ?email=... and returns the user's
    id, email and fullname if found.
    """

    def get(self, request):
        email = request.query_params.get("email")

        if not email:
            return Response(
                {"error": "Email is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            validate_email(email)
        except ValidationError:
            return Response(
                {"error": "Invalid email format."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(email__iexact=email).first()
        if user is None:
            return Response(
                {"error": "Email not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(UserMiniSerializer(user).data, status=status.HTTP_200_OK)
