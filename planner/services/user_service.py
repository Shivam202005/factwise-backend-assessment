
import json

from django.db import IntegrityError, transaction

from user_base import UserBase
from planner.models import User
from planner.services.validators import (
    parse_request,
    validate_string,
    get_object,
)


class UserService(UserBase):
    """Concrete implementation of user management APIs."""

    def create_user(self, request: str) -> str:
        data = parse_request(request)

        name = validate_string(data, "name", 64)
        display_name = validate_string(
            data, "display_name", 64
        )

        try:
            with transaction.atomic():
                user = User.objects.create(
                    name=name,
                    display_name=display_name,
                )
        except IntegrityError as exc:
            raise ValueError(
                "Username already exists."
            ) from exc

        return json.dumps({"id": str(user.id)})

    def list_users(self) -> str:
        users = User.objects.order_by(
            "creation_time", "id"
        )

        result = [
            {
                "name": user.name,
                "display_name": user.display_name,
                "creation_time": user.creation_time.isoformat(),
            }
            for user in users
        ]

        return json.dumps(result)

    def describe_user(self, request: str) -> str:
        data = parse_request(request)

        user = get_object(User, data.get("id"))

        result = {
            "name": user.name,
            "description": user.display_name,
            "creation_time": user.creation_time.isoformat(),
        }

        return json.dumps(result)

    def update_user(self, request: str) -> str:
        data = parse_request(request)

        updates = data.get("user")

        if not isinstance(updates, dict):
            raise ValueError(
                "user must contain an object."
            )

        name = validate_string(updates, "name", 64)
        display_name = validate_string(
            updates, "display_name", 128
        )

        with transaction.atomic():
            user = get_object(User, data.get("id"))

            if name != user.name:
                raise ValueError(
                    "Username cannot be changed."
                )

            user.display_name = display_name
            user.save(update_fields=["display_name"])

        return json.dumps({})

    def get_user_teams(self, request: str) -> str:
        data = parse_request(request)

        user = get_object(User, data.get("id"))

        teams = user.teams.order_by(
            "creation_time", "id"
        )

        result = [
            {
                "name": team.name,
                "description": team.description,
                "creation_time": team.creation_time.isoformat(),
            }
            for team in teams
        ]

        return json.dumps(result)
