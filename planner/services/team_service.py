
import json

from django.db import IntegrityError, transaction

from team_base import TeamBase
from planner.models import Team, User
from planner.services.validators import (
    parse_request,
    validate_string,
    validate_id,
    get_object,
)


class TeamService(TeamBase):
    """Concrete implementation of team management APIs."""

    @staticmethod
    def _serialize_team(team):
        return {
            "name": team.name,
            "description": team.description,
            "creation_time": team.creation_time.isoformat(),
            "admin": str(team.admin_id),
        }

    @staticmethod
    def _validate_users(data):
        users = data.get("users")

        if not isinstance(users, list):
            raise ValueError("users must be a list.")

        if len(users) > 50:
            raise ValueError(
                "Maximum 50 users allowed per operation."
            )

        user_ids = {
            validate_id(user_id, "user_id")
            for user_id in users
        }

        existing_users = User.objects.in_bulk(user_ids)

        if len(existing_users) != len(user_ids):
            raise ValueError(
                "One or more users do not exist."
            )

        return list(existing_users.values())

    def create_team(self, request: str) -> str:
        data = parse_request(request)

        name = validate_string(data, "name", 64)
        description = validate_string(
            data, "description", 128, allow_empty=True
        )

        try:
            with transaction.atomic():
                admin = get_object(
                    User, data.get("admin"), "admin"
                )

                team = Team.objects.create(
                    name=name,
                    description=description,
                    admin=admin,
                )

                team.members.add(admin)

        except IntegrityError as exc:
            raise ValueError(
                "Team name already exists."
            ) from exc

        return json.dumps({"id": str(team.id)})

    def list_teams(self) -> str:
        teams = Team.objects.order_by(
            "creation_time", "id"
        )

        return json.dumps([
            self._serialize_team(team)
            for team in teams
        ])

    def describe_team(self, request: str) -> str:
        data = parse_request(request)

        team = get_object(Team, data.get("id"))

        return json.dumps(
            self._serialize_team(team)
        )

    def update_team(self, request: str) -> str:
        data = parse_request(request)

        updates = data.get("team")

        if not isinstance(updates, dict):
            raise ValueError(
                "team must contain an object."
            )

        name = validate_string(updates, "name", 64)

        description = validate_string(
            updates,
            "description",
            128,
            allow_empty=True,
        )

        try:
            with transaction.atomic():
                team = get_object(
                    Team, data.get("id")
                )

                admin = get_object(
                    User, updates.get("admin"), "admin"
                )

                team.name = name
                team.description = description
                team.admin = admin

                team.save(
                    update_fields=[
                        "name",
                        "description",
                        "admin",
                    ]
                )

                team.members.add(admin)

        except IntegrityError as exc:
            raise ValueError(
                "Team name already exists."
            ) from exc

        return json.dumps({})

    @transaction.atomic
    def add_users_to_team(self, request: str) -> str:
        data = parse_request(request)

        team = get_object(Team, data.get("id"))
        users = self._validate_users(data)

        team.members.add(*users)

        return json.dumps({})

    @transaction.atomic
    def remove_users_from_team(self, request: str) -> str:
        data = parse_request(request)

        team = get_object(Team, data.get("id"))
        users = self._validate_users(data)

        if any(user.id == team.admin_id for user in users):
            raise ValueError(
                "Cannot remove the team administrator."
            )

        team.members.remove(*users)

        return json.dumps({})

    def list_team_users(self, request: str) -> str:
        data = parse_request(request)

        team = get_object(Team, data.get("id"))

        users = team.members.order_by("name", "id")

        result = [
            {
                "id": str(user.id),
                "name": user.name,
                "display_name": user.display_name,
            }
            for user in users
        ]

        return json.dumps(result)
