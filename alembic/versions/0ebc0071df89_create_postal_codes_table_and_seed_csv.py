"""create postal_codes table and seed csv

Revision ID: 0ebc0071df89
Revises: 0001_profile_auth
Create Date: 2026-01-07 10:23:34.360110
"""

from typing import Sequence, Union
from pathlib import Path
import csv

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "0ebc0071df89"
down_revision: Union[str, Sequence[str], None] = "0001_profile_auth"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    conn = op.get_bind()

    # 1️⃣ TABLE CREATE
    conn.execute(
        sa.text(
            """
            CREATE TABLE IF NOT EXISTS postal_codes (
                id SERIAL PRIMARY KEY,
                "Postal_Code" VARCHAR(20),
                "Address" TEXT,
                "City" VARCHAR(255),
                "Province" VARCHAR(255),
                "District" VARCHAR(255)
            );
            """
        )
    )

    # 2️⃣ CSV PATH (Docker + local compatible)
    csv_path = (
        Path(__file__).resolve()
        .parents[2]
        / "app"
        / "db"
        / "data"
        / "Polish_zip_codes.csv"
    )

    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    # 3️⃣ READ CSV
    rows: list[dict] = []

    with open(csv_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)

        for row in reader:
            rows.append(
                {
                    "Postal_Code": row["Postal_code"].strip(),
                    "Address": row["Address"].strip(),
                    "City": row["City"].strip(),
                    "Province": row["Province"].strip(),
                    "District": row["District"].strip(),
                }
            )


    if rows:
        conn.execute(
            sa.text(
                """
                INSERT INTO postal_codes
                ("Postal_Code", "Address", "City", "Province", "District")
                VALUES
                (:Postal_Code, :Address, :City, :Province, :District)
                """
            ),
            rows,
        )


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("DROP TABLE IF EXISTS postal_codes"))
