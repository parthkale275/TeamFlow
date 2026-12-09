
from datetime import date, datetime, time, timezone

from teamflow.exceptions import (
    NotAWorkspaceMember,
    PermissionDenied,
    TaskNotFoundError,
    ValidationError,
)
from teamflow.models.task import Task, TaskStatus
from teamflow.models.workspace import WorkspaceRole
from teamflow.repositories.base import TaskRepositoryProtocol


class TaskService:
    def __init__(
        self,
        repository: TaskRepositoryProtocol,
        workspace_repository=None,
        *,
        allow_legacy_access: bool = False,
    ):
        self.repository = repository
        self.workspace_repository = workspace_repository
        self.allow_legacy_access = allow_legacy_access

    def _require_actor_context(self, actor_id: int | None) -> None:
        if self.allow_legacy_access:
            return

        if self.workspace_repository is None or actor_id is None:
            raise PermissionDenied("Authenticated workspace context required")

    def _require_membership(self, workspace_id: int, user_id: int):
        if self.allow_legacy_access:
            return None

        self._require_actor_context(user_id)

        membership = self.workspace_repository.get_membership(
            workspace_id,
            user_id,
        )

        if membership is None:
            raise NotAWorkspaceMember()

        return membership

    def _get_task_for_user(self, task_id: int, actor_id: int | None) -> Task:
        if self.allow_legacy_access:
            task = self.repository.get_by_id(task_id)
        else:
            self._require_actor_context(actor_id)
            task = self.repository.get_by_id_for_user(task_id, actor_id)

        if task is None:
            raise TaskNotFoundError(task_id)

        return task

    def _authorize_mutation(
        self,
        task: Task,
        actor_id: int | None,
        *,
        allow_assignee: bool = False,
    ) -> None:
        if self.allow_legacy_access:
            return

        self._require_actor_context(actor_id)
        membership = self._require_membership(task.workspace_id, actor_id)

        privileged = membership.role in {
            WorkspaceRole.OWNER,
            WorkspaceRole.ADMIN,
        }
        is_creator = task.created_by == actor_id
        is_assignee = allow_assignee and task.assignee_id == actor_id

        if not (privileged or is_creator or is_assignee):
            raise PermissionDenied()

    def create_task(
        self,
        title: str,
        description: str,
        workspace_id: int,
        created_by: int,
        assignee_id: int | None = None,
        due_date: date | None = None,
    ) -> Task:
        if workspace_id <= 0:
            raise ValidationError("Invalid workspace ID")

        if created_by <= 0:
            raise ValidationError("Invalid creator ID")

        if not self.allow_legacy_access:
            self._require_membership(workspace_id, created_by)

            if assignee_id is not None:
                assignee_membership = self.workspace_repository.get_membership(
                    workspace_id,
                    assignee_id,
                )
                if assignee_membership is None:
                    raise ValidationError(
                        "Assignee must be a member of the workspace"
                    )

        task = Task(
            task_id=None,
            title=title,
            description=description,
            workspace_id=workspace_id,
            created_by=created_by,
            assignee_id=assignee_id,
            due_date=(
                datetime.combine(due_date, time.min, tzinfo=timezone.utc)
                if due_date is not None
                else None
            ),
        )

        return self.repository.add(task)

    def get_all_tasks(
        self,
        status: TaskStatus | None = None,
        workspace_id: int | None = None,
        limit: int = 100,
        offset: int = 0,
        actor_id: int | None = None,
    ) -> list[Task]:
        if self.allow_legacy_access:
            return self.repository.get_all(
                status=status,
                workspace_id=workspace_id,
                limit=limit,
                offset=offset,
            )

        self._require_actor_context(actor_id)

        if workspace_id is not None:
            self._require_membership(workspace_id, actor_id)

        return self.repository.get_all_for_user(
            user_id=actor_id,
            status=status,
            workspace_id=workspace_id,
            limit=limit,
            offset=offset,
        )

    def get_task(self, task_id: int, actor_id: int | None = None) -> Task:
        return self._get_task_for_user(task_id, actor_id)

    def update_task_title(
        self,
        task_id: int,
        new_title: str,
        actor_id: int | None = None,
    ) -> Task:
        task = self._get_task_for_user(task_id, actor_id)
        self._authorize_mutation(task, actor_id)

        task.title = new_title
        self.repository.update(task)
        return task

    def update_task_status(
        self,
        task_id: int,
        new_status: TaskStatus,
        actor_id: int | None = None,
    ) -> Task:
        task = self._get_task_for_user(task_id, actor_id)
        self._authorize_mutation(
            task,
            actor_id,
            allow_assignee=True,
        )

        task.status = new_status
        self.repository.update(task)
        return task

    def delete_task(self, task_id: int, actor_id: int | None = None) -> None:
        task = self._get_task_for_user(task_id, actor_id)
        self._authorize_mutation(task, actor_id)

        if not self.repository.delete(task.task_id):
            raise TaskNotFoundError(task_id)
