
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from teamflow.db.models import MembershipRow, TaskRow
from teamflow.exceptions import StorageError
from teamflow.models.task import Task, TaskStatus


class PostgresTaskRepository:

    def __init__(self, db: Session):
        self.db = db

    # ---------- Conversion ----------

    def _row_to_task(self, row: TaskRow) -> Task:
        return Task(
            task_id=row.task_id,
            title=row.title,
            description=row.description,
            workspace_id=row.workspace_id,
            created_by=row.created_by,
            assignee_id=row.assignee_id,
            due_date=row.due_date,
            status=TaskStatus(row.status),
        )

    def _task_to_row(self, task: Task) -> TaskRow:
        return TaskRow(
            title=task.title,
            description=task.description,
            status=task.status.value,
            workspace_id=task.workspace_id,
            created_by=task.created_by,
            assignee_id=task.assignee_id,
            due_date=task.due_date,
        )

    # ---------- Existing repository API ----------

    def add(self, task: Task) -> Task:
        try:
            row = self._task_to_row(task)
            self.db.add(row)
            self.db.commit()
            self.db.refresh(row)

            task.task_id = row.task_id
            return self._row_to_task(row)

        except SQLAlchemyError as error:
            self.db.rollback()
            raise StorageError("Database operation failed") from error

    def get_all(
        self,
        status: TaskStatus | None = None,
        workspace_id: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Task]:
        try:
            statement = select(TaskRow)

            if status is not None:
                statement = statement.where(TaskRow.status == status.value)

            if workspace_id is not None:
                statement = statement.where(
                    TaskRow.workspace_id == workspace_id
                )

            statement = statement.order_by(TaskRow.task_id)

            if limit is not None:
                statement = statement.limit(limit)

            statement = statement.offset(offset)

            rows = self.db.scalars(statement).all()
            return [self._row_to_task(row) for row in rows]

        except SQLAlchemyError as error:
            self.db.rollback()
            raise StorageError("Database operation failed") from error

    def get_by_id(self, task_id: int) -> Task | None:
        try:
            row = self.db.get(TaskRow, task_id)

            if row is None:
                return None

            return self._row_to_task(row)

        except SQLAlchemyError as error:
            self.db.rollback()
            raise StorageError("Database operation failed") from error

    # ---------- User-scoped queries ----------

    def get_all_for_user(
        self,
        user_id: int,
        status: TaskStatus | None = None,
        workspace_id: int | None = None,
        limit: int | None = None,
        offset: int = 0,
    ) -> list[Task]:
        try:
            statement = (
                select(TaskRow)
                .join(
                    MembershipRow,
                    MembershipRow.workspace_id == TaskRow.workspace_id,
                )
                .where(MembershipRow.user_id == user_id)
            )

            if status is not None:
                statement = statement.where(TaskRow.status == status.value)

            if workspace_id is not None:
                statement = statement.where(
                    TaskRow.workspace_id == workspace_id
                )

            statement = statement.order_by(TaskRow.task_id)

            if limit is not None:
                statement = statement.limit(limit)

            statement = statement.offset(offset)

            rows = self.db.scalars(statement).all()
            return [self._row_to_task(row) for row in rows]

        except SQLAlchemyError as error:
            self.db.rollback()
            raise StorageError("Database operation failed") from error

    def get_by_id_for_user(
        self,
        task_id: int,
        user_id: int,
    ) -> Task | None:
        try:
            statement = (
                select(TaskRow)
                .join(
                    MembershipRow,
                    MembershipRow.workspace_id == TaskRow.workspace_id,
                )
                .where(
                    TaskRow.task_id == task_id,
                    MembershipRow.user_id == user_id,
                )
            )

            row = self.db.scalar(statement)

            if row is None:
                return None

            return self._row_to_task(row)

        except SQLAlchemyError as error:
            self.db.rollback()
            raise StorageError("Database operation failed") from error

    # ---------- Mutations ----------

    def update(self, updated_task: Task) -> bool:
        try:
            row = self.db.get(TaskRow, updated_task.task_id)

            if row is None:
                return False

            row.title = updated_task.title
            row.description = updated_task.description
            row.status = updated_task.status.value
            row.workspace_id = updated_task.workspace_id
            row.created_by = updated_task.created_by
            row.assignee_id = updated_task.assignee_id
            row.due_date = updated_task.due_date

            self.db.commit()
            return True

        except SQLAlchemyError as error:
            self.db.rollback()
            raise StorageError("Database operation failed") from error

    def delete(self, task_id: int) -> bool:
        try:
            row = self.db.get(TaskRow, task_id)

            if row is None:
                return False

            self.db.delete(row)
            self.db.commit()
            return True

        except SQLAlchemyError as error:
            self.db.rollback()
            raise StorageError("Database operation failed") from error
