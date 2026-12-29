import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ExclusaoLote(Base):
    __tablename__ = "exclusoes_lote"
    __table_args__ = (
        CheckConstraint(
            "status IN ('PENDENTE','EXCLUINDO','CONCLUIDA','FALHOU','RESTAURANDO','RESTAURADA','EXPIRADA')",
            name="ck_exclusao_lote_status"),
        CheckConstraint("modo IN ('INSTRUMENTO','SELECIONADOS')", name="ck_exclusao_lote_modo"),
        Index("ix_exclusoes_lote_worker", "status", "lease_ate", "criado_em"),
        Index("ix_exclusoes_lote_instrumento", "instrumento_id", "criado_em"),
    )
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True)
    instrumento_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("instrumentos.id", ondelete="RESTRICT"), nullable=False)
    usuario_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False)
    agente: Mapped[str] = mapped_column(String(255), nullable=False)
    modo: Mapped[str] = mapped_column(String(16), nullable=False)
    registro_ids: Mapped[list | None] = mapped_column(JSONB)
    cursor: Mapped[str | None] = mapped_column(String(255))
    cursor_max: Mapped[str | None] = mapped_column(String(255))
    criado_ate: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    restauracao_cursor: Mapped[str | None] = mapped_column(String(255))
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="PENDENTE")
    total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    processados: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    ignorados: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    restaurados: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lease_token: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    lease_ate: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expira_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    backup_limpo_em: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    erro: Mapped[str | None] = mapped_column(String(255))
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    atualizado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())


class ExclusaoLoteItem(Base):
    __tablename__ = "exclusoes_lote_itens"
    __table_args__ = (
        Index("ix_exclusao_lote_itens_status", "lote_id", "status", "registro_id"),
    )
    lote_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("exclusoes_lote.id", ondelete="RESTRICT"), primary_key=True)
    registro_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    anterior: Mapped[dict] = mapped_column(JSONB, nullable=False)
    criado_em: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
