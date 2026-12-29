"""Reversible bulk record deletion with a recovery window."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "20261229_000020"
down_revision = "20261227_000019"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "exclusoes_lote",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("instrumento_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("instrumentos.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("usuario_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("agente", sa.String(255), nullable=False),
        sa.Column("modo", sa.String(16), nullable=False),
        sa.Column("registro_ids", postgresql.JSONB()),
        sa.Column("cursor", sa.String(255)),
        sa.Column("cursor_max", sa.String(255)),
        sa.Column("criado_ate", sa.DateTime(timezone=True)),
        sa.Column("restauracao_cursor", sa.String(255)),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("total", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("processados", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("ignorados", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("restaurados", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("lease_token", postgresql.UUID(as_uuid=True)),
        sa.Column("lease_ate", sa.DateTime(timezone=True)),
        sa.Column("expira_em", sa.DateTime(timezone=True)),
        sa.Column("backup_limpo_em", sa.DateTime(timezone=True)),
        sa.Column("erro", sa.String(255)),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('PENDENTE','EXCLUINDO','CONCLUIDA','FALHOU','RESTAURANDO','RESTAURADA','EXPIRADA')",
            name="ck_exclusao_lote_status"),
        sa.CheckConstraint("modo IN ('INSTRUMENTO','SELECIONADOS')", name="ck_exclusao_lote_modo"),
    )
    op.create_index("ix_exclusoes_lote_worker", "exclusoes_lote", ["status", "lease_ate", "criado_em"])
    op.create_index("ix_exclusoes_lote_instrumento", "exclusoes_lote", ["instrumento_id", "criado_em"])
    op.create_table(
        "exclusoes_lote_itens",
        sa.Column("lote_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("exclusoes_lote.id", ondelete="RESTRICT"), primary_key=True),
        sa.Column("registro_id", sa.String(255), primary_key=True),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("anterior", postgresql.JSONB(), nullable=False),
        sa.Column("criado_em", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_exclusao_lote_itens_status", "exclusoes_lote_itens",
                    ["lote_id", "status", "registro_id"])


def downgrade():
    bind = op.get_bind()
    if bind.scalar(sa.text("SELECT EXISTS (SELECT 1 FROM exclusoes_lote)")):
        raise RuntimeError("Preserve o historico de exclusoes em lote antes de reverter.")
    op.drop_index("ix_exclusao_lote_itens_status", table_name="exclusoes_lote_itens")
    op.drop_table("exclusoes_lote_itens")
    op.drop_index("ix_exclusoes_lote_instrumento", table_name="exclusoes_lote")
    op.drop_index("ix_exclusoes_lote_worker", table_name="exclusoes_lote")
    op.drop_table("exclusoes_lote")
