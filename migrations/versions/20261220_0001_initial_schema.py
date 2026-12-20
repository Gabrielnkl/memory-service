"""Create users and messages tables."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261220_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("metadata", postgresql.JSONB(), nullable=False),
        sa.PrimaryKeyConstraint("user_id"),
    )
    op.create_table(
        "messages",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("embedding_id", sa.String(), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.user_id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_messages_user_id", "messages", ["user_id"])
    op.create_index(
        "idx_messages_user_timestamp", "messages", ["user_id", sa.text("timestamp DESC")]
    )
    op.create_index("idx_messages_embedding_id", "messages", ["embedding_id"])


def downgrade() -> None:
    op.drop_index("idx_messages_embedding_id", table_name="messages")
    op.drop_index("idx_messages_user_timestamp", table_name="messages")
    op.drop_index("idx_messages_user_id", table_name="messages")
    op.drop_table("messages")
    op.drop_table("users")
