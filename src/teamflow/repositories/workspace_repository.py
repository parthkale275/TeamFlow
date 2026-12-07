
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from teamflow.db.models import MembershipRow, WorkspaceRow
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

            # Both records are committed together.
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

    # ---------- Membership operations ----------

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
