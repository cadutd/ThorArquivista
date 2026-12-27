"""Portable portal images, keeping existing branding unchanged."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "20261227_000019"
down_revision = "20261020_000018"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("configuracao_portal", sa.Column("imagens", JSONB(), nullable=False, server_default="{}"))


def downgrade():
    op.drop_column("configuracao_portal", "imagens")
