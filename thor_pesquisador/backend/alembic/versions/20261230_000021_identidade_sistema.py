"""Separate public and internal branding without changing existing portal settings."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "20261230_000021"
down_revision = "20261229_000020"
branch_labels = None
depends_on = None


def upgrade():
    for name in ("cabecalho", "area_interna"):
        op.add_column("configuracao_portal", sa.Column(name, JSONB(), nullable=False, server_default="{}"))


def downgrade():
    op.drop_column("configuracao_portal", "area_interna")
    op.drop_column("configuracao_portal", "cabecalho")
