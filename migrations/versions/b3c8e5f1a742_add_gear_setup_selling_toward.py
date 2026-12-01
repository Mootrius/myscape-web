"""add gear_setups.selling_toward

Revision ID: b3c8e5f1a742
Revises: a7d2f4c81e59
Create Date: 2026-12-01 12:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

# revision identifiers, used by Alembic.
revision: str = 'b3c8e5f1a742'
down_revision: Union[str, Sequence[str], None] = 'a7d2f4c81e59'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Purchase Goals "Selling toward" list -- see GearSetup.selling_toward in
    app/models.py. Existing setups start with an empty list."""
    op.add_column(
        "gear_setups",
        sa.Column("selling_toward", JSONB(), nullable=False, server_default=sa.text("'[]'::jsonb")),
    )


def downgrade() -> None:
    op.drop_column("gear_setups", "selling_toward")
