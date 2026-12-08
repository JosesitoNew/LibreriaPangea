"""precio y autor opcionales (catálogo importado)

Revision ID: b7c1d2e3f4a5
Revises: 93efefabea01
Create Date: 2026-12-01 20:00:00

El catálogo real casi no trae precio ni autor: NULL significa «no definido».
La restricción ck_libro_precio (precio_venta > 0) sigue valiendo: NULL la cumple.
"""
from alembic import op
import sqlalchemy as sa


revision = "b7c1d2e3f4a5"
down_revision = "93efefabea01"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("libro") as lote:
        lote.alter_column("autor", existing_type=sa.String(length=150), nullable=True)
        lote.alter_column("precio_venta", existing_type=sa.Numeric(precision=10, scale=2), nullable=True)


def downgrade():
    op.execute("UPDATE libro SET autor = 'Sin autor' WHERE autor IS NULL")
    op.execute("UPDATE libro SET precio_venta = 0.01 WHERE precio_venta IS NULL")
    with op.batch_alter_table("libro") as lote:
        lote.alter_column("autor", existing_type=sa.String(length=150), nullable=False)
        lote.alter_column("precio_venta", existing_type=sa.Numeric(precision=10, scale=2), nullable=False)
