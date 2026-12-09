from datetime import date, datetime
from zoneinfo import ZoneInfo

from pydantic import ValidationError as PydanticValidationError

from teamflow.exceptions import NotAWorkspaceMember
from teamflow.models.task_draft import TaskDraft
from teamflow.repositories.user_repository import UserRepository
from teamflow.repositories.workspace_repository import WorkspaceRepository
from teamflow.services.ai_task_parser import AIServiceError


class AITaskService:
    def __init__(
        self,
        parser,
        workspace_repository: WorkspaceRepository,
        user_repository: UserRepository,
    ):
        self.parser = parser
        self.workspace_repository = workspace_repository
        self.user_repository = user_repository

    def parse_task(
        self,
        text: str,
        workspace_id: int,
        user_id: int,
        timezone: str = "Asia/Kolkata",
    ) -> TaskDraft:
        membership = self.workspace_repository.get_membership(
            workspace_id,
            user_id,
        )

        if membership is None:
            raise NotAWorkspaceMember("You are not a member of this workspace")

        if self.parser is None:
            raise AIServiceError("AI feature not configured")

        raw_draft = self.parser.parse(
            text=text,
            today=datetime.now(ZoneInfo(timezone)).date().isoformat(),
        )

        if not isinstance(raw_draft, dict):
            raise AIServiceError("AI returned invalid task data")

        try:
            title = raw_draft.get("title")
            description = raw_draft.get("description")
            assignee_hint = raw_draft.get("assignee_hint")
            raw_due_date = raw_draft.get("due_date")

            if not isinstance(title, str):
                raise AIServiceError("AI returned an invalid title")

            if not isinstance(description, str):
                raise AIServiceError("AI returned an invalid description")

            title = title.strip()
            description = description.strip()

            if not title:
                raise AIServiceError("AI returned invalid task data")

            if len(title) > 200:
                title = title[:200].rstrip()

            due_date = None
            warnings = []

            if raw_due_date is not None:
                try:
                    due_date = date.fromisoformat(raw_due_date)
                except (TypeError, ValueError):
                    warnings.append("Could not understand the due date")

            assignee_id = self._resolve_assignee(
                workspace_id,
                assignee_hint,
            )

            if assignee_hint and assignee_id is None:
                warnings.append("Assignee could not be matched")

            return TaskDraft(
                title=title,
                description=description,
                assignee_id=assignee_id,
                due_date=due_date,
                warnings=warnings,
            )

        except (PydanticValidationError, AttributeError, TypeError) as exc:
            raise AIServiceError("AI returned invalid task data") from exc

    def _resolve_assignee(
        self,
        workspace_id: int,
        assignee_hint: str | None,
    ) -> int | None:
        if not isinstance(assignee_hint, str) or not assignee_hint.strip():
            return None

        hint = assignee_hint.strip().casefold()
        matches = []

        for membership in self.workspace_repository.list_members(workspace_id):
            user = self.user_repository.get_by_id(membership.user_id)

            if user is None:
                continue

            email_username = user.email.split("@", 1)[0].casefold()

            if email_username == hint:
                matches.append(user.user_id)

        if len(matches) != 1:
            return None

        return matches[0]
