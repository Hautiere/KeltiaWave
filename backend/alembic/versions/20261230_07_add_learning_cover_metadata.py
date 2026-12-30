"""Optional lesson cover metadata, preserving existing lessons.

Revision ID: 20261230_07
Revises: 20260822_06
"""
from alembic import op
import sqlalchemy as sa

revision = "20261230_07"
down_revision = "20260822_06"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("learning_lessons", sa.Column("cover_metadata", sa.JSON(), nullable=True))


def downgrade():
    op.drop_column("learning_lessons", "cover_metadata")
