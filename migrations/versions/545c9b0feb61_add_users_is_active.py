"""add users is_active

Revision ID: 545c9b0feb61
Revises: c3044662eff4
Create Date: 2026-03-25 17:50:44.242307

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '545c9b0feb61'
down_revision = 'c3044662eff4'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    existing_cols = {row[1] for row in bind.execute(sa.text("PRAGMA table_info(users)"))}
    if "is_active" not in existing_cols:
        # SQLite requires DEFAULT for NOT NULL when table has rows.
        op.execute("ALTER TABLE users ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1")


def downgrade():
    # SQLite downgrade not supported for this migration (column removal requires table rebuild).
    pass
