from rest_framework import serializers
from django.contrib.auth import get_user_model

from tasks_app.models import Task, Comment
from boards_app.api.serializers import UserMiniSerializer

User = get_user_model()


class TaskSerializer(serializers.ModelSerializer):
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
        return 0


class TaskCreateSerializer(serializers.ModelSerializer):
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
        board = self.context["board"]
        if user is not None and not board.members.filter(pk=user.pk).exists():
            raise serializers.ValidationError(
                {field_name: "User must be a member of the board."}
            )

    def validate(self, attrs):
        self._check_member(attrs.get("assignee"), "assignee_id")
        self._check_member(attrs.get("reviewer"), "reviewer_id")
        return attrs


class UserMiniSerializer(serializers.ModelSerializer):
    fullname = serializers.CharField(source="first_name", read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "fullname"]


class TaskUpdateSerializer(serializers.ModelSerializer):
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
    author = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "created_at", "author", "content"]
        read_only_fields = ["id", "created_at", "author"]

    def get_author(self, obj):
        return obj.author.first_name or obj.author.username