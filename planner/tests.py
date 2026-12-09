
import json
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import TestCase, override_settings
from django.utils import timezone

from planner.models import ProjectBoard, Task
from planner.services.user_service import UserService
from planner.services.team_service import TeamService
from planner.services.board_service import ProjectBoardService


class PlannerTests(TestCase):

    def setUp(self):
        self.users = UserService()
        self.teams = TeamService()
        self.boards = ProjectBoardService()

        self.admin_id = self.create_user("admin", "Admin User")
        self.member_id = self.create_user("member", "Team Member")

        self.team_id = json.loads(
            self.teams.create_team(json.dumps({
                "name": "Engineering",
                "description": "Engineering team",
                "admin": self.admin_id,
            }))
        )["id"]

        self.teams.add_users_to_team(json.dumps({
            "id": self.team_id,
            "users": [self.member_id],
        }))

    def create_user(self, name, display_name):
        return json.loads(
            self.users.create_user(json.dumps({
                "name": name,
                "display_name": display_name,
            }))
        )["id"]

    def create_board(self, name="Sprint 1"):
        return json.loads(
            self.boards.create_board(json.dumps({
                "name": name,
                "description": "Development sprint",
                "team_id": self.team_id,
                "creation_time": timezone.now().isoformat(),
            }))
        )["id"]

    def create_task(self, board_id, title="Development"):
        return json.loads(
            self.boards.add_task(json.dumps({
                "board_id": board_id,
                "title": title,
                "description": "Implement feature",
                "user_id": self.member_id,
                "creation_time": timezone.now().isoformat(),
            }))
        )["id"]

    # USER MANAGEMENT

    def test_create_user(self):
        user_id = self.create_user("new_user", "New User")
        self.assertTrue(uuid.UUID(user_id))

    def test_list_users(self):
        result = json.loads(self.users.list_users())
        self.assertEqual(len(result), 2)

    def test_describe_user(self):
        result = json.loads(
            self.users.describe_user(json.dumps({
                "id": self.admin_id,
            }))
        )
        self.assertEqual(result["name"], "admin")

    def test_update_user(self):
        self.users.update_user(json.dumps({
            "id": self.admin_id,
            "user": {
                "name": "admin",
                "display_name": "Updated Admin",
            },
        }))

        result = json.loads(
            self.users.describe_user(json.dumps({
                "id": self.admin_id,
            }))
        )

        self.assertEqual(result["description"], "Updated Admin")

    def test_duplicate_user(self):
        with self.assertRaises(ValueError):
            self.create_user("admin", "Duplicate User")

    def test_username_cannot_change(self):
        with self.assertRaises(ValueError):
            self.users.update_user(json.dumps({
                "id": self.admin_id,
                "user": {
                    "name": "changed",
                    "display_name": "Admin",
                },
            }))

    def test_username_length(self):
        with self.assertRaises(ValueError):
            self.create_user("a" * 65, "Invalid User")

    def test_display_name_length(self):
        with self.assertRaises(ValueError):
            self.create_user("long_name", "a" * 65)

    def test_invalid_json(self):
        with self.assertRaises(ValueError):
            self.users.create_user("invalid-json")

    def test_unknown_user(self):
        with self.assertRaises(ValueError):
            self.users.describe_user(json.dumps({
                "id": str(uuid.uuid4()),
            }))

    def test_get_user_teams(self):
        result = json.loads(
            self.users.get_user_teams(json.dumps({
                "id": self.member_id,
            }))
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Engineering")

    # TEAM MANAGEMENT

    def test_create_team(self):
        result = json.loads(
            self.teams.create_team(json.dumps({
                "name": "Testing",
                "description": "QA Team",
                "admin": self.admin_id,
            }))
        )

        self.assertTrue(uuid.UUID(result["id"]))

    def test_list_teams(self):
        result = json.loads(self.teams.list_teams())
        self.assertEqual(len(result), 1)

    def test_describe_team(self):
        result = json.loads(
            self.teams.describe_team(json.dumps({
                "id": self.team_id,
            }))
        )

        self.assertEqual(result["name"], "Engineering")

    def test_update_team(self):
        self.teams.update_team(json.dumps({
            "id": self.team_id,
            "team": {
                "name": "Updated Engineering",
                "description": "Updated description",
                "admin": self.admin_id,
            },
        }))

        result = json.loads(
            self.teams.describe_team(json.dumps({
                "id": self.team_id,
            }))
        )

        self.assertEqual(result["name"], "Updated Engineering")

    def test_duplicate_team(self):
        with self.assertRaises(ValueError):
            self.teams.create_team(json.dumps({
                "name": "Engineering",
                "description": "Duplicate",
                "admin": self.admin_id,
            }))

    def test_invalid_admin(self):
        with self.assertRaises(ValueError):
            self.teams.create_team(json.dumps({
                "name": "Invalid Team",
                "description": "Invalid admin",
                "admin": str(uuid.uuid4()),
            }))

    def test_add_team_members(self):
        new_id = self.create_user("tester", "Tester")

        self.teams.add_users_to_team(json.dumps({
            "id": self.team_id,
            "users": [new_id],
        }))

        result = json.loads(
            self.teams.list_team_users(json.dumps({
                "id": self.team_id,
            }))
        )

        self.assertEqual(len(result), 3)

    def test_remove_team_members(self):
        self.teams.remove_users_from_team(json.dumps({
            "id": self.team_id,
            "users": [self.member_id],
        }))

        result = json.loads(
            self.teams.list_team_users(json.dumps({
                "id": self.team_id,
            }))
        )

        self.assertEqual(len(result), 1)

    def test_cannot_remove_admin(self):
        with self.assertRaises(ValueError):
            self.teams.remove_users_from_team(json.dumps({
                "id": self.team_id,
                "users": [self.admin_id],
            }))

    def test_list_team_users(self):
        result = json.loads(
            self.teams.list_team_users(json.dumps({
                "id": self.team_id,
            }))
        )

        self.assertEqual(len(result), 2)

    def test_member_batch_limit(self):
        with self.assertRaises(ValueError):
            self.teams.add_users_to_team(json.dumps({
                "id": self.team_id,
                "users": [self.member_id] * 51,
            }))

    # BOARD AND TASK MANAGEMENT

    def test_create_board(self):
        board_id = self.create_board()
        board = ProjectBoard.objects.get(id=board_id)
        self.assertEqual(board.status, "OPEN")

    def test_duplicate_board(self):
        self.create_board()

        with self.assertRaises(ValueError):
            self.create_board()

    def test_add_task(self):
        board_id = self.create_board()
        task_id = self.create_task(board_id)

        task = Task.objects.get(id=task_id)
        self.assertEqual(task.status, "OPEN")

    def test_duplicate_task(self):
        board_id = self.create_board()
        self.create_task(board_id)

        with self.assertRaises(ValueError):
            self.create_task(board_id)

    def test_update_task_status(self):
        board_id = self.create_board()
        task_id = self.create_task(board_id)

        self.boards.update_task_status(json.dumps({
            "id": task_id,
            "status": "IN_PROGRESS",
        }))

        task = Task.objects.get(id=task_id)
        self.assertEqual(task.status, "IN_PROGRESS")

    def test_invalid_task_status(self):
        board_id = self.create_board()
        task_id = self.create_task(board_id)

        with self.assertRaises(ValueError):
            self.boards.update_task_status(json.dumps({
                "id": task_id,
                "status": "INVALID",
            }))

    def test_cannot_close_incomplete_board(self):
        board_id = self.create_board()
        self.create_task(board_id)

        with self.assertRaises(ValueError):
            self.boards.close_board(json.dumps({
                "id": board_id,
            }))

    def test_close_completed_board(self):
        board_id = self.create_board()
        task_id = self.create_task(board_id)

        self.boards.update_task_status(json.dumps({
            "id": task_id,
            "status": "COMPLETE",
        }))

        self.boards.close_board(json.dumps({
            "id": board_id,
        }))

        board = ProjectBoard.objects.get(id=board_id)

        self.assertEqual(board.status, "CLOSED")
        self.assertIsNotNone(board.end_time)

    def test_cannot_add_task_to_closed_board(self):
        board_id = self.create_board()

        self.boards.close_board(json.dumps({
            "id": board_id,
        }))

        with self.assertRaises(ValueError):
            self.create_task(board_id)

    def test_list_open_boards(self):
        self.create_board("Open Board")

        closed_id = self.create_board("Closed Board")

        self.boards.close_board(json.dumps({
            "id": closed_id,
        }))

        result = json.loads(
            self.boards.list_boards(json.dumps({
                "id": self.team_id,
            }))
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Open Board")

    def test_export_board(self):
        board_id = self.create_board()
        self.create_task(board_id)

        with TemporaryDirectory() as temp_dir:
            with override_settings(BASE_DIR=Path(temp_dir)):
                result = json.loads(
                    self.boards.export_board(json.dumps({
                        "id": board_id,
                    }))
                )

                report = (
                    Path(temp_dir)
                    / "out"
                    / result["out_file"]
                )

                self.assertTrue(report.exists())

                content = report.read_text(encoding="utf-8")

                self.assertIn("PROJECT BOARD REPORT", content)
                self.assertIn("Development", content)
