
import json

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from project_board_base import ProjectBoardBase
from planner.models import ProjectBoard, Task, Team, User

from planner.services.validators import (
    parse_request,
    validate_string,
    validate_datetime,
    get_object,
)


class ProjectBoardService(ProjectBoardBase):
    """Concrete implementation of project board and task APIs."""

    def create_board(self, request: str) -> str:
        data = parse_request(request)

        name = validate_string(data, "name", 64)

        description = validate_string(
            data, "description", 128, allow_empty=True
        )

        creation_time = validate_datetime(
            data.get("creation_time")
        )

        team = get_object(
            Team, data.get("team_id"), "team_id"
        )

        try:
            with transaction.atomic():
                board = ProjectBoard.objects.create(
                    name=name,
                    description=description,
                    team=team,
                    creation_time=creation_time,
                    status=ProjectBoard.Status.OPEN,
                )

        except IntegrityError as exc:
            raise ValueError(
                "Board name already exists in this team."
            ) from exc

        return json.dumps({"id": str(board.id)})

    @transaction.atomic
    def close_board(self, request: str) -> str:
        data = parse_request(request)

        board = get_object(
            ProjectBoard, data.get("id")
        )

        if board.status == ProjectBoard.Status.CLOSED:
            raise ValueError("Board is already closed.")

        incomplete_tasks = board.tasks.exclude(
            status=Task.Status.COMPLETE
        ).exists()

        if incomplete_tasks:
            raise ValueError(
                "All tasks must be complete before closing the board."
            )

        board.status = ProjectBoard.Status.CLOSED
        board.end_time = timezone.now()

        board.save(
            update_fields=["status", "end_time"]
        )

        return json.dumps({})

    def add_task(self, request: str) -> str:
        data = parse_request(request)

        title = validate_string(data, "title", 64)

        description = validate_string(
            data, "description", 128, allow_empty=True
        )

        creation_time = validate_datetime(
            data.get("creation_time")
        )

        try:
            with transaction.atomic():

                board = get_object(
                    ProjectBoard,
                    data.get("board_id"),
                    "board_id",
                )

                if board.status != ProjectBoard.Status.OPEN:
                    raise ValueError(
                        "Tasks can only be added to an open board."
                    )

                user = get_object(
                    User,
                    data.get("user_id"),
                    "user_id",
                )

                if not board.team.members.filter(
                    pk=user.id
                ).exists():
                    raise ValueError(
                        "Assigned user must be a member of the board's team."
                    )

                task = Task.objects.create(
                    title=title,
                    description=description,
                    board=board,
                    user=user,
                    creation_time=creation_time,
                    status=Task.Status.OPEN,
                )

        except IntegrityError as exc:
            raise ValueError(
                "Task title already exists on this board."
            ) from exc

        return json.dumps({"id": str(task.id)})

    @transaction.atomic
    def update_task_status(self, request: str) -> str:
        data = parse_request(request)

        status = data.get("status")

        if status not in Task.Status.values:
            raise ValueError(
                "Status must be OPEN, IN_PROGRESS or COMPLETE."
            )

        task = get_object(
            Task, data.get("id")
        )

        if task.board.status == ProjectBoard.Status.CLOSED:
            raise ValueError(
                "Cannot update tasks on a closed board."
            )

        task.status = status
        task.save(update_fields=["status"])

        return json.dumps({})

    def list_boards(self, request: str) -> str:
        data = parse_request(request)

        team = get_object(
            Team, data.get("id")
        )

        boards = team.boards.filter(
            status=ProjectBoard.Status.OPEN
        ).order_by("creation_time", "id")

        result = [
            {
                "id": str(board.id),
                "name": board.name,
            }
            for board in boards
        ]

        return json.dumps(result)

    def export_board(self, request: str) -> str:
        data = parse_request(request)

        board = get_object(
            ProjectBoard, data.get("id")
        )

        tasks = list(
            board.tasks.select_related("user")
            .order_by("creation_time", "id")
        )

        total = len(tasks)

        completed = sum(
            task.status == Task.Status.COMPLETE
            for task in tasks
        )

        in_progress = sum(
            task.status == Task.Status.IN_PROGRESS
            for task in tasks
        )

        open_tasks = total - completed - in_progress

        progress = (
            completed / total * 100
            if total else 0
        )

        bar_length = 20
        filled = int(progress / 100 * bar_length)

        progress_bar = (
            "#" * filled
            + "-" * (bar_length - filled)
        )

        lines = [
            "=" * 72,
            "                 FACTWISE PROJECT BOARD REPORT",
            "=" * 72,
            f"Board       : {board.name}",
            f"Board ID    : {board.id}",
            f"Team        : {board.team.name}",
            f"Description : {board.description}",
            f"Status      : {board.status}",
            f"Created     : {board.creation_time.isoformat()}",
            f"Closed      : {board.end_time.isoformat() if board.end_time else 'N/A'}",
            "",
            "-" * 72,
            "PROJECT SUMMARY",
            "-" * 72,
            f"Total Tasks : {total}",
            f"Open        : {open_tasks}",
            f"In Progress : {in_progress}",
            f"Completed   : {completed}",
            f"Progress    : [{progress_bar}] {progress:.1f}%",
            "",
            "=" * 72,
            "TASK DETAILS",
            "=" * 72,
        ]

        for status in Task.Status.values:

            grouped_tasks = [
                task for task in tasks
                if task.status == status
            ]

            lines.extend([
                "",
                f"[{status}] ({len(grouped_tasks)} tasks)",
                "-" * 72,
            ])

            if not grouped_tasks:
                lines.append("No tasks.")
                continue

            for index, task in enumerate(grouped_tasks, 1):
                lines.extend([
                    f"{index}. {task.title}",
                    f"   ID          : {task.id}",
                    f"   Description : {task.description}",
                    f"   Assigned to : {task.user.display_name}",
                    f"   Created     : {task.creation_time.isoformat()}",
                    "",
                ])

        lines.extend([
            "=" * 72,
            f"Generated at: {timezone.now().isoformat()}",
            "End of Report",
            "=" * 72,
        ])

        output_dir = settings.BASE_DIR / "out"
        output_dir.mkdir(parents=True, exist_ok=True)

        filename = f"board_{board.id}.txt"

        output_path = output_dir / filename

        output_path.write_text(
            "\n".join(lines),
            encoding="utf-8",
        )

        return json.dumps({
            "out_file": filename
        })
