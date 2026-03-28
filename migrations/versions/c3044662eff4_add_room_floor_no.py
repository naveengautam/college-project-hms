"""add room floor_no

Revision ID: c3044662eff4
Revises: 93b0e291a84b
Create Date: 2026-03-18 17:25:31.966101

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = 'c3044662eff4'
down_revision = '93b0e291a84b'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    existing_cols = {row[1] for row in bind.execute(sa.text("PRAGMA table_info(rooms)"))}
    if "floor_no" not in existing_cols:
        op.execute("ALTER TABLE rooms ADD COLUMN floor_no INTEGER")


def downgrade():
    # SQLite downgrade not supported for this migration (column removal requires table rebuild).
    pass
