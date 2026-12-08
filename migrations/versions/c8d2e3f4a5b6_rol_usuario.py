"""rol «usuario» (solo visualiza) junto a cajero (vendedor) y administrador

Revision ID: c8d2e3f4a5b6
Revises: b7c1d2e3f4a5
Create Date: 2026-12-01 21:00:00
"""
from alembic import op
import sqlalchemy as sa


revision = "c8d2e3f4a5b6"
down_revision = "b7c1d2e3f4a5"
branch_labels = None
depends_on = None


def _tabla(roles):
    """Definición completa de la tabla usuario, para que SQLite la recree con la nueva restricción."""
    lista = ", ".join(f"'{r}'" for r in roles)
    return sa.Table(
        "usuario", sa.MetaData(),
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("correo", sa.String(length=120), nullable=False),
        sa.Column("contrasena_hash", sa.String(length=255), nullable=False),
        sa.Column("rol", sa.String(length=20), nullable=False),
        sa.Column("activo", sa.Boolean(), nullable=False),
        sa.Column("intentos_fallidos", sa.Integer(), nullable=False),
        sa.Column("bloqueado_hasta", sa.DateTime(), nullable=True),
        sa.CheckConstraint(f"rol IN ({lista})", name="ck_usuario_rol"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("correo"),
    )


def upgrade():
    with op.batch_alter_table("usuario", copy_from=_tabla(("usuario", "vendedor", "administrador"))):
        pass


def downgrade():
    op.execute("UPDATE usuario SET rol = 'vendedor', activo = 0 WHERE rol = 'usuario'")
    with op.batch_alter_table("usuario", copy_from=_tabla(("vendedor", "administrador"))):
        pass
