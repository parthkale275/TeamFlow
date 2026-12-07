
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
    def __init__(self, repository: TaskRepositoryProtocol, workspace_repository=None):
        self.repository = repository
        self.workspace_repository = workspace_repository

    def _require_membership(self, workspace_id: int, user_id: int):
        if self.workspace_repository is None:
            return None

        membership = self.workspace_repository.get_membership(
            workspace_id,
            user_id,
        )

        if membership is None:
            raise NotAWorkspaceMember()

        return membership

    def _get_task_for_user(self, task_id: int, actor_id: int | None):
        if self.workspace_repository is not None and actor_id is not None:
            task = self.repository.get_by_id_for_user(task_id, actor_id)
        else:
            task = self.repository.get_by_id(task_id)

        if task is None:
            raise TaskNotFoundError(task_id)

        return task

    def _authorize_mutation(self, task: Task, actor_id: int | None) -> None:
        # Legacy JSON/CLI use has no workspace repository or actor context.
        if self.workspace_repository is None or actor_id is None:
            return

        membership = self._require_membership(task.workspace_id, actor_id)

        allowed_roles = {WorkspaceRole.OWNER, WorkspaceRole.ADMIN}

        if task.created_by != actor_id and membership.role not in allowed_roles:
            raise PermissionDenied()

    def create_task(
        self,
        title: str,
        description: str,
        workspace_id: int,
        created_by: int,
        assignee_id: int | None = None,
    ) -> Task:
        if workspace_id <= 0:
            raise ValidationError("Invalid workspace ID")

        if created_by <= 0:
            raise ValidationError("Invalid creator ID")

        if self.workspace_repository is not None:
            self._require_membership(workspace_id, created_by)

            if assignee_id is not None:
                self._require_membership(workspace_id, assignee_id)

        task = Task(
            task_id=None,
            title=title,
            description=description,
            workspace_id=workspace_id,
            created_by=created_by,
            assignee_id=assignee_id,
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
        if self.workspace_repository is not None and actor_id is not None:
            if workspace_id is not None:
                self._require_membership(workspace_id, actor_id)

            return self.repository.get_all_for_user(
                user_id=actor_id,
                status=status,
                workspace_id=workspace_id,
                limit=limit,
                offset=offset,
            )

        return self.repository.get_all(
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
        self._authorize_mutation(task, actor_id)

        task.status = new_status
        self.repository.update(task)
        return task

    def delete_task(self, task_id: int, actor_id: int | None = None) -> None:
        task = self._get_task_for_user(task_id, actor_id)
        self._authorize_mutation(task, actor_id)

        if not self.repository.delete(task.task_id):
            raise TaskNotFoundError(task_id)
