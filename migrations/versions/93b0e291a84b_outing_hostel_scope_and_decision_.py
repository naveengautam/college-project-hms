"""outing hostel scope and decision comments

Revision ID: 93b0e291a84b
Revises: e14ecb437a69
Create Date: 2026-03-18 17:16:25.887589

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '93b0e291a84b'
down_revision = 'e14ecb437a69'
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    existing_cols = {row[1] for row in bind.execute(sa.text("PRAGMA table_info(outing_requests)"))}

    if "hostel_id" not in existing_cols:
        op.execute("ALTER TABLE outing_requests ADD COLUMN hostel_id INTEGER")
    if "decision_comment" not in existing_cols:
        op.execute("ALTER TABLE outing_requests ADD COLUMN decision_comment TEXT")
    if "decided_at" not in existing_cols:
        op.execute("ALTER TABLE outing_requests ADD COLUMN decided_at DATETIME")

    # SQLite: create index if missing. (FK constraints can't be reliably added post-hoc.)
    op.execute("CREATE INDEX IF NOT EXISTS ix_outing_requests_hostel_id ON outing_requests (hostel_id)")


def downgrade():
    # SQLite downgrade not supported for this migration (columns/index removal requires table rebuild).
    pass
