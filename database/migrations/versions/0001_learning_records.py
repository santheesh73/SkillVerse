"""Create persistent learner records and demo identities."""

from alembic import op
import sqlalchemy as sa

revision = "0001_learning_records"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "demo_identities",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("token", sa.String(64), nullable=False, unique=True),
        sa.Column("expires", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "learning_records",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("owner", sa.String(64), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("created", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revision", sa.Integer, nullable=False),
        sa.Column("payload", sa.JSON, nullable=False),
    )
    op.create_index("ix_learning_records_owner", "learning_records", ["owner"])
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TABLE demo_identities ENABLE ROW LEVEL SECURITY")
        op.execute("ALTER TABLE learning_records ENABLE ROW LEVEL SECURITY")


def downgrade():
    op.drop_table("learning_records")
    op.drop_table("demo_identities")
