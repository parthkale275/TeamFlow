
from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from teamflow.db.models import MembershipRow, TaskRow, WorkspaceRow
from teamflow.exceptions import StorageError
from teamflow.models.workspace import (
    Membership,
    Workspace,
    WorkspaceRole,
)


class WorkspaceRepository:

    def __init__(self, db: Session):
        self.db = db

    # ---------- Conversion ----------

    def _row_to_workspace(self, row: WorkspaceRow) -> Workspace:
        return Workspace(
            workspace_id=row.workspace_id,
            name=row.name,
            created_by=row.created_by,
            created_at=row.created_at,
        )

    def _row_to_membership(self, row: MembershipRow) -> Membership:
        return Membership(
            membership_id=row.membership_id,
            workspace_id=row.workspace_id,
            user_id=row.user_id,
            role=WorkspaceRole(row.role),
            created_at=row.created_at,
        )

    # ---------- Workspace operations ----------

    def create(self, workspace: Workspace, owner_id: int) -> Workspace:
        try:
            workspace_row = WorkspaceRow(
                name=workspace.name,
                created_by=owner_id,
            )

            self.db.add(workspace_row)
            self.db.flush()

            owner_membership = MembershipRow(
                workspace_id=workspace_row.workspace_id,
                user_id=owner_id,
                role=WorkspaceRole.OWNER.value,
            )

            self.db.add(owner_membership)
            self.db.commit()
            self.db.refresh(workspace_row)

            return self._row_to_workspace(workspace_row)

        except IntegrityError:
            self.db.rollback()
            raise

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to create workspace") from exc

    def get_by_id(self, workspace_id: int) -> Workspace | None:
        try:
            row = self.db.get(WorkspaceRow, workspace_id)

            if row is None:
                return None

            return self._row_to_workspace(row)

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to retrieve workspace") from exc

    def delete(self, workspace_id: int) -> bool:
        try:
            row = self.db.get(WorkspaceRow, workspace_id)

            if row is None:
                return False

            self.db.delete(row)
            self.db.commit()

            return True

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to delete workspace") from exc

    def list_for_user(self, user_id: int) -> list[Workspace]:
        try:
            statement = (
                select(WorkspaceRow)
                .join(
                    MembershipRow,
                    WorkspaceRow.workspace_id
                    == MembershipRow.workspace_id,
                )
                .where(MembershipRow.user_id == user_id)
                .order_by(WorkspaceRow.workspace_id)
            )

            rows = self.db.scalars(statement).all()

            return [
                self._row_to_workspace(row)
                for row in rows
            ]

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to list workspaces") from exc

    # ---------- Membership queries ----------

    def get_membership(
        self,
        workspace_id: int,
        user_id: int,
    ) -> Membership | None:
        try:
            statement = select(MembershipRow).where(
                MembershipRow.workspace_id == workspace_id,
                MembershipRow.user_id == user_id,
            )

            row = self.db.scalar(statement)

            if row is None:
                return None

            return self._row_to_membership(row)

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to retrieve membership") from exc

    def list_members(self, workspace_id: int) -> list[Membership]:
        try:
            statement = (
                select(MembershipRow)
                .where(MembershipRow.workspace_id == workspace_id)
                .order_by(MembershipRow.membership_id)
            )

            rows = self.db.scalars(statement).all()

            return [
                self._row_to_membership(row)
                for row in rows
            ]

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to list workspace members") from exc

    def count_owners(self, workspace_id: int) -> int:
        try:
            statement = select(func.count()).select_from(
                MembershipRow
            ).where(
                MembershipRow.workspace_id == workspace_id,
                MembershipRow.role == WorkspaceRole.OWNER.value,
            )

            return self.db.scalar(statement) or 0

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to count workspace owners") from exc

    # ---------- Existing membership mutations ----------

    def add_member(self, membership: Membership) -> Membership:
        try:
            row = MembershipRow(
                workspace_id=membership.workspace_id,
                user_id=membership.user_id,
                role=membership.role.value,
            )

            self.db.add(row)
            self.db.commit()
            self.db.refresh(row)

            return self._row_to_membership(row)

        except IntegrityError:
            self.db.rollback()
            raise

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to add workspace member") from exc

    def remove_member(
        self,
        workspace_id: int,
        user_id: int,
    ) -> bool:
        try:
            statement = select(MembershipRow).where(
                MembershipRow.workspace_id == workspace_id,
                MembershipRow.user_id == user_id,
            )

            row = self.db.scalar(statement)

            if row is None:
                return False

            self.db.delete(row)
            self.db.commit()

            return True

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to remove workspace member") from exc

    def update_role(
        self,
        workspace_id: int,
        user_id: int,
        new_role: WorkspaceRole,
    ) -> Membership | None:
        try:
            statement = select(MembershipRow).where(
                MembershipRow.workspace_id == workspace_id,
                MembershipRow.user_id == user_id,
            )

            row = self.db.scalar(statement)

            if row is None:
                return None

            row.role = new_role.value

            self.db.commit()
            self.db.refresh(row)

            return self._row_to_membership(row)

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError("Unable to update member role") from exc

    # ---------- Atomic workspace operations ----------

    @contextmanager
    def locked_workspace(
        self,
        workspace_id: int,
    ) -> Iterator[Workspace | None]:
        """
        Lock a workspace row for the duration of a membership operation.

        All service-level membership mutations use this context manager.
        The lock serializes concurrent changes to the same workspace.
        """

        try:
            statement = (
                select(WorkspaceRow)
                .where(WorkspaceRow.workspace_id == workspace_id)
                .with_for_update()
            )

            row = self.db.scalar(statement)

            workspace = (
                self._row_to_workspace(row)
                if row is not None
                else None
            )

            yield workspace

            self.db.commit()

        except SQLAlchemyError as exc:
            self.db.rollback()
            raise StorageError(
                "Unable to complete workspace operation"
            ) from exc

        except Exception:
            self.db.rollback()
            raise

    def add_member_locked(self, membership: Membership) -> Membership:
        """Add a member without committing; caller holds workspace lock."""

        row = MembershipRow(
            workspace_id=membership.workspace_id,
            user_id=membership.user_id,
            role=membership.role.value,
        )

        self.db.add(row)
        self.db.flush()
        self.db.refresh(row)

        return self._row_to_membership(row)

    def remove_member_locked(
        self,
        workspace_id: int,
        user_id: int,
    ) -> bool:
        """Remove a member and unassign their tasks within the same transaction."""

        statement = select(MembershipRow).where(
            MembershipRow.workspace_id == workspace_id,
            MembershipRow.user_id == user_id,
        )

        row = self.db.scalar(statement)

        if row is None:
            return False

        self.db.execute(
            update(TaskRow)
            .where(
                TaskRow.workspace_id == workspace_id,
                TaskRow.assignee_id == user_id,
            )
            .values(assignee_id=None)
        )

        self.db.delete(row)
        self.db.flush()

        return True

    def update_role_locked(
        self,
        workspace_id: int,
        user_id: int,
        new_role: WorkspaceRole,
    ) -> Membership | None:
        """Update a role without committing; caller holds workspace lock."""

        statement = select(MembershipRow).where(
            MembershipRow.workspace_id == workspace_id,
            MembershipRow.user_id == user_id,
        )

        row = self.db.scalar(statement)

        if row is None:
            return None

        row.role = new_role.value
        self.db.flush()
        self.db.refresh(row)

        return self._row_to_membership(row)

    def delete_locked(self, workspace_id: int) -> bool:
        """Delete a workspace without committing; caller holds its lock."""

        row = self.db.get(WorkspaceRow, workspace_id)

        if row is None:
            return False

        self.db.delete(row)
        self.db.flush()

        return True
