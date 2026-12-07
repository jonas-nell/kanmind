from django.conf import settings
from django.db import models


class Board(models.Model):
    """
    A kanban board with one owner and any number of members.

    The owner is the user who created the board. Members are the
    other users who have access to it.
    """
    title = models.CharField(max_length=255)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='owned_boards',
    )
    members = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='boards',
        blank=True,
    )

    def __str__(self):
        return self.title
