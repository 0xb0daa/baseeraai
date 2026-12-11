"""Optional retention of original uploads."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("documents", sa.Column("original", sa.LargeBinary(), nullable=True))
    op.add_column("documents", sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_documents_expires_at", "documents", ["expires_at"])


def downgrade():
    op.drop_index("ix_documents_expires_at", table_name="documents")
    op.drop_column("documents", "expires_at")
    op.drop_column("documents", "original")
