from rest_framework import serializers
from django.contrib.auth import get_user_model

from tasks_app.models import Task, Comment
from boards_app.api.serializers import UserMiniSerializer

User = get_user_model()


class TaskSerializer(serializers.ModelSerializer):
    """
    Read representation of a task.

    Users are returned as nested objects (id, email, fullname) instead
    of plain IDs.
    """
    assignee = UserMiniSerializer(read_only=True)
    reviewer = UserMiniSerializer(read_only=True)
    comments_count = serializers.SerializerMethodField()

    class Meta:
        model = Task
        fields = [
            "id",
            "board",
            "title",
            "description",
            "status",
            "priority",
            "assignee",
            "reviewer",
            "due_date",
            "comments_count",
        ]

    def get_comments_count(self, obj):
        """Number of comments on the task."""
        return obj.comments.count()


class TaskCreateSerializer(serializers.ModelSerializer):
    """
    Validates the data for creating a task.

    The board is not part of the input. The view has to pass it as
    serializer context (context={"board": board}) and set it when
    saving. Assignee and reviewer are sent as user IDs and must be
    members of that board.
    """
    assignee_id = serializers.PrimaryKeyRelatedField(
        source="assignee",
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
    )
    reviewer_id = serializers.PrimaryKeyRelatedField(
        source="reviewer",
        queryset=User.objects.all(),
        required=False,
        allow_null=True,
    )

    class Meta:
        model = Task
        fields = [
            "title",
            "description",
            "status",
            "priority",
            "assignee_id",
            "reviewer_id",
            "due_date",
        ]

    def _check_member(self, user, field_name):
        """Raise a validation error if the user is not on the board."""
        board = self.context["board"]
        if user is not None and not board.members.filter(pk=user.pk).exists():
            raise serializers.ValidationError(
                {field_name: "User must be a member of the board."}
            )

    def validate(self, attrs):
        """Make sure assignee and reviewer (if given) are board members."""
        self._check_member(attrs.get("assignee"), "assignee_id")
        self._check_member(attrs.get("reviewer"), "reviewer_id")
        return attrs


class UserMiniSerializer(serializers.ModelSerializer):
    """Minimal user representation (id, email, fullname)."""
    fullname = serializers.CharField(source="first_name", read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "fullname"]


class TaskUpdateSerializer(serializers.ModelSerializer):
    """
    Handles updates of an existing task.

    Assignee and reviewer are written as IDs (assignee_id, reviewer_id)
    and returned as nested user objects (assignee, reviewer).
    """
    assignee_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), source="assignee",
        required=False, allow_null=True,
    )
    reviewer_id = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.all(), source="reviewer",
        required=False, allow_null=True,
    )
    assignee = UserMiniSerializer(read_only=True)
    reviewer = UserMiniSerializer(read_only=True)

    class Meta:
        model = Task
        fields = [
            "id", "title", "description", "status", "priority",
            "assignee", "assignee_id", "reviewer", "reviewer_id", "due_date",
        ]
        read_only_fields = ["id"]

    def validate(self, attrs):
        """
        Reject board changes and check assignee/reviewer membership.

        Uses self.instance, so this serializer only works for updates
        of an existing task, not for creating one.
        """
        if "board" in self.initial_data:
            raise serializers.ValidationError(
                {"board": "Changing the board is not allowed."})

        board = self.instance.board
        member_ids = set(board.members.values_list(
            "id", flat=True)) | {board.owner_id}

        for field in ("assignee", "reviewer"):
            user = attrs.get(field)
            if user is not None and user.id not in member_ids:
                raise serializers.ValidationError(
                    {f"{field}_id": "User must be a member of the board."}
                )
        return attrs

class CommentSerializer(serializers.ModelSerializer):
    """
    Representation of a task comment.

    Only "content" is writable. The view has to set the task and the
    author when saving, e.g. serializer.save(task=task, author=request.user).
    """
    author = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "created_at", "author", "content"]
        read_only_fields = ["id", "created_at", "author"]

    def get_author(self, obj):
        """Return the author's full name, or the username as a fallback."""
        return obj.author.first_name or obj.author.username