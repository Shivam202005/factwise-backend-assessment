
# FactWise - Team Project Planner

A Django-based backend application for managing users, teams,
project boards, and tasks. The application implements all 18 API
methods specified in the provided base classes.

## Features

- User creation, retrieval, and updates
- Team management and member administration
- Project board creation and closure
- Task creation, assignment, and status management
- JSON-based request and response handling
- Input validation and exception handling
- Persistent local SQLite storage
- Formatted text-based board reports
- 33 automated tests

## Technology Stack

- Python 3.11
- Django 5.2
- SQLite
- Django ORM
- Python JSON and UUID modules
- Django Test Framework

## Project Structure

```text
factwise-python/
├── config/
│   ├── settings.py
│   └── urls.py
├── planner/
│   ├── migrations/
│   ├── services/
│   │   ├── validators.py
│   │   ├── user_service.py
│   │   ├── team_service.py
│   │   └── board_service.py
│   ├── models.py
│   └── tests.py
├── db/
├── out/
├── user_base.py
├── team_base.py
├── project_board_base.py
├── manage.py
├── requirements.txt
├── ProblemStatement.md
└── README.md
```

## Installation and Setup

Clone the repository and navigate to the project directory.

Create and activate a virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

For Windows:

```bash
.venv\Scripts\activate
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create the required storage directories if necessary:

```bash
mkdir -p db out
```

Apply database migrations:

```bash
python manage.py migrate
```

Verify the project configuration:

```bash
python manage.py check
```

## API Implementation

The original base classes are preserved. Concrete implementations
extend these classes through inheritance.

### User Management

| Method | Description |
|---|---|
| create_user | Create a user with a unique username |
| list_users | Retrieve all users |
| describe_user | Retrieve a specific user |
| update_user | Update user details |
| get_user_teams | Retrieve teams associated with a user |

### Team Management

| Method | Description |
|---|---|
| create_team | Create a team with a valid administrator |
| list_teams | Retrieve all teams |
| describe_team | Retrieve specific team details |
| update_team | Update team details and administrator |
| add_users_to_team | Add members to a team |
| remove_users_from_team | Remove members from a team |
| list_team_users | Retrieve team members |

### Project Board Management

| Method | Description |
|---|---|
| create_board | Create a project board |
| close_board | Close a board after all tasks are complete |
| add_task | Create and assign a task |
| update_task_status | Update a task's status |
| list_boards | Retrieve open boards for a team |
| export_board | Generate a formatted text report |

## API Usage Example

Start the Django shell:

```bash
python manage.py shell
```

Create a user, team, board, and task:

```python
import json
from django.utils import timezone

from planner.services.user_service import UserService
from planner.services.team_service import TeamService
from planner.services.board_service import ProjectBoardService

users = UserService()
teams = TeamService()
boards = ProjectBoardService()

user_id = json.loads(
    users.create_user(json.dumps({
        "name": "demo_user",
        "display_name": "Demo User"
    }))
)["id"]

team_id = json.loads(
    teams.create_team(json.dumps({
        "name": "Demo Team",
        "description": "Example development team",
        "admin": user_id
    }))
)["id"]

board_id = json.loads(
    boards.create_board(json.dumps({
        "name": "Sprint 1",
        "description": "Development sprint",
        "team_id": team_id,
        "creation_time": timezone.now().isoformat()
    }))
)["id"]

task_id = json.loads(
    boards.add_task(json.dumps({
        "board_id": board_id,
        "title": "Implement API",
        "description": "Develop backend functionality",
        "user_id": user_id,
        "creation_time": timezone.now().isoformat()
    }))
)["id"]

boards.update_task_status(json.dumps({
    "id": task_id,
    "status": "COMPLETE"
}))

boards.close_board(json.dumps({
    "id": board_id
}))

print(boards.export_board(json.dumps({
    "id": board_id
})))
```

All API methods accept JSON strings where required and return
JSON-encoded responses.

The APIs are implemented as Python service methods, as specified
by the provided base classes. HTTP endpoints are not required
to invoke these methods.

## Architecture and Design Decisions

### Service Layer

Business logic is separated from database models through dedicated
service classes. This preserves the provided interfaces while
keeping the implementation modular and maintainable.

### Data Persistence

SQLite was selected because it provides reliable, lightweight,
file-based persistence without requiring an external database server.

Application data is stored in:

```text
db/planner.sqlite3
```

The database is accessed through Django ORM rather than direct
file operations.

### Data Integrity

UUIDs are used as primary keys. Foreign keys, unique constraints,
check constraints, and database transactions help maintain
consistency and prevent invalid records.

### Input Validation

Reusable validation functions handle malformed JSON, invalid
identifiers, missing fields, string length constraints, and
invalid timestamps.

Invalid requests raise descriptive ValueError exceptions.

### Performance

Database filtering, existence checks, bulk user retrieval,
and select_related queries are used where appropriate to
reduce unnecessary database operations.

### Board Export

Board reports are generated in the out directory and include
board details, team information, task assignments, status-wise
task grouping, and completion statistics.

## Assumptions

1. The add_task request includes a board_id field because the
   original method documentation does not specify how a task
   is associated with a board.

2. The user_id field in add_task represents a user identifier,
   despite the placeholder in the original documentation.

3. The description returned by describe_user represents the
   user's display_name, since no separate user description
   field is specified.

4. User display names are limited to 64 characters during
   creation and 128 characters during updates.

5. Team administrators are automatically included as team members.

6. An administrator cannot be removed directly from their team.
   The administrator must first be replaced.

7. The 50-user limit applies to each add or remove request.

8. Only existing members of the relevant team can be assigned tasks.

9. Newly created boards and tasks have an OPEN status.

10. Closed boards cannot receive new tasks or task status updates.

11. Empty boards can be closed because they have no incomplete tasks.

12. Successful modification operations with unspecified response
    formats return an empty JSON object.

13. Creation timestamps use ISO-8601 format. Timestamps without
    timezone information use the configured application timezone.

14. Names are trimmed and uniqueness is case-sensitive.
    Repeated membership additions and removals are idempotent.

## Automated Testing

Run the complete test suite:

```bash
python manage.py test planner -v 2
```

Test results:

- Total tests: 33
- Passed: 33
- Failed: 0

The test suite covers all API methods, duplicate records,
invalid JSON, invalid identifiers, length constraints, team
membership rules, board lifecycle rules, and report generation.

Django uses an isolated test database to avoid modifying
application data.

## Submission Notes

The repository excludes generated databases, exported reports,
virtual environments, installed libraries, and Python cache files.

Database tables can be recreated using the included migrations.

## Author

Shivam Gupta

BE Computer Engineering
Rajiv Gandhi Institute of Technology, Mumbai
