
import uuid

from django.db import models
from django.utils import timezone


class User(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(max_length=64, unique=True)
    display_name = models.CharField(max_length=128)
    creation_time = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.display_name


class Team(models.Model):
    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(max_length=64, unique=True)
    description = models.CharField(max_length=128)
    creation_time = models.DateTimeField(auto_now_add=True)

    admin = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="administered_teams",
    )

    members = models.ManyToManyField(
        User,
        related_name="teams",
        blank=True,
    )

    def __str__(self):
        return self.name


class ProjectBoard(models.Model):

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        CLOSED = "CLOSED", "Closed"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(max_length=64)
    description = models.CharField(max_length=128)

    team = models.ForeignKey(
        Team,
        on_delete=models.CASCADE,
        related_name="boards",
    )

    creation_time = models.DateTimeField(default=timezone.now)

    end_time = models.DateTimeField(
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.OPEN,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["team", "name"],
                name="unique_board_name_per_team",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=["OPEN", "CLOSED"]),
                name="valid_board_status",
            ),
        ]

    def __str__(self):
        return self.name


class Task(models.Model):

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETE = "COMPLETE", "Complete"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )

    title = models.CharField(max_length=64)
    description = models.CharField(max_length=128)

    board = models.ForeignKey(
        ProjectBoard,
        on_delete=models.CASCADE,
        related_name="tasks",
    )

    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="assigned_tasks",
    )

    creation_time = models.DateTimeField(default=timezone.now)

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.OPEN,
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["board", "title"],
                name="unique_task_title_per_board",
            ),
            models.CheckConstraint(
                condition=models.Q(
                    status__in=["OPEN", "IN_PROGRESS", "COMPLETE"]
                ),
                name="valid_task_status",
            ),
        ]

    def __str__(self):
        return self.title
