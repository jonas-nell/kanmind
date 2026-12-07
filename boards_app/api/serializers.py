from django.contrib.auth.models import User
from rest_framework import serializers
from boards_app.models import Board
from tasks_app.models import Task


class BoardCreateSerializer(serializers.ModelSerializer):
    """
    Validates the data for creating a new board.

    The owner is not part of the input. It is not a serializer field,
    so the view has to set it, e.g. serializer.save(owner=request.user).
    """
    members = serializers.PrimaryKeyRelatedField(
        many=True, queryset=User.objects.all()
    )

    class Meta:
        model = Board
        fields = ["title", "members"]


class BoardListSerializer(serializers.ModelSerializer):
    """
    Compact board representation for the board overview.

    Besides the basic fields it provides counters, which are computed
    per board by the get_* methods below.
    """
    member_count = serializers.SerializerMethodField()
    ticket_count = serializers.SerializerMethodField()
    tasks_to_do_count = serializers.SerializerMethodField()
    tasks_high_prio_count = serializers.SerializerMethodField()
    owner_id = serializers.IntegerField(source="owner.id", read_only=True)

    class Meta:
        model = Board
        fields = [
            "id", "title", "member_count", "ticket_count",
            "tasks_to_do_count", "tasks_high_prio_count", "owner_id",
        ]

    def get_member_count(self, obj):
        """Number of members (the owner is only counted if also a member)."""
        return obj.members.count()

    def get_ticket_count(self, obj):
        """Total number of tasks on the board."""
        return obj.tasks.count()

    def get_tasks_to_do_count(self, obj):
        """Number of tasks that still have the status "to-do"."""
        return obj.tasks.filter(status="to-do").count()

    def get_tasks_high_prio_count(self, obj):
        """Number of tasks with the priority "high"."""
        return obj.tasks.filter(priority="high").count()


class UserMiniSerializer(serializers.ModelSerializer):
    """
    Minimal user representation (id, email, fullname).

    Reused wherever users are nested in other responses, so the
    structure is the same everywhere.
    """
    fullname = serializers.CharField(source="first_name")

    class Meta:
        model = User
        fields = ["id", "email", "fullname"]


class BoardTaskSerializer(serializers.ModelSerializer):
    """Task representation used inside the board detail response."""
    assignee = UserMiniSerializer(read_only=True)
    reviewer = UserMiniSerializer(read_only=True)
    comments_count = serializers.IntegerField(
        source="comments.count", read_only=True)

    class Meta:
        model = Task
        fields = [
            "id", "title", "description", "status", "priority",
            "assignee", "reviewer", "due_date", "comments_count",
        ]


class BoardDetailSerializer(serializers.ModelSerializer):
    """
    Full board representation with its members and tasks (read only).
    """
    owner_id = serializers.IntegerField(read_only=True)
    members = UserMiniSerializer(many=True, read_only=True)
    tasks = BoardTaskSerializer(many=True, read_only=True)

    class Meta:
        model = Board
        fields = ["id", "title", "owner_id", "members", "tasks"]


class BoardUpdateSerializer(serializers.ModelSerializer):
    """
    Handles partial or full updates of a board's title and members.

    Input and output are split for the members: they are written as a
    list of user IDs (members) and returned as full user objects
    (members_data), together with the owner (owner_data).
    """
    members = serializers.PrimaryKeyRelatedField(
        many=True, queryset=User.objects.all(), write_only=True, required=False
    )
    owner_data = UserMiniSerializer(source="owner", read_only=True)
    members_data = UserMiniSerializer(
        source="members", many=True, read_only=True)

    class Meta:
        model = Board
        fields = ["id", "title", "members", "owner_data", "members_data"]

    def update(self, instance, validated_data):
        """
        Update the title and, if sent, replace the member list.

        If "members" is missing from the request, the current members
        stay untouched.
        """
        members = validated_data.pop("members", None)
        instance = super().update(instance, validated_data)
        if members is not None:
            # owner always stays a member
            instance.members.set(set(members) | {instance.owner})
        return instance
