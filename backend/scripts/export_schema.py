"""Exporte le schéma réel de la base SQLite dans db/schema.sql (livrable « BDD init »).

Le schéma est lu dans `sqlite_master` après les migrations : c'est exactement ce
qu'Alembic a créé (tables, contraintes CHECK, clés étrangères, index partiel RM4).

Lancement depuis backend/ :

    uv run alembic upgrade head
    uv run python -m scripts.export_schema
"""

import sys
from pathlib import Path

from sqlalchemy import Connection, text

import app.models  # noqa: F401  (enregistre les tables dans Base.metadata)
from app.core.config import BACKEND_DIR
from app.core.database import Base, engine, now

SCHEMA_PATH = BACKEND_DIR / "db" / "schema.sql"

HEADER = """\
-- Schéma de la base du chatbot d'assistance client Tsenako (SQLite)
-- Généré par `uv run python -m scripts.export_schema` le {date}
-- à partir des migrations Alembic (révision {revision}).
--
-- Création d'une base vide :   sqlite3 chatbot.sqlite < schema.sql
-- Données de démo (≥ 10 lignes par table) : uv run python -m scripts.seed
--
-- Les dates sont stockées en heure de Madagascar (GMT+3), sans fuseau.

PRAGMA foreign_keys = ON;
"""


def build_schema(connection: Connection) -> str:
    rows = connection.execute(
        text(
            "SELECT type, name, tbl_name, sql FROM sqlite_master "
            "WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' "
            "AND tbl_name != 'alembic_version'"
        )
    ).all()
    revision = connection.execute(
        text("SELECT version_num FROM alembic_version")
    ).scalar()

    # Tables dans l'ordre des dépendances (clés étrangères), chacune suivie de ses index.
    order = {
        table.name: index for index, table in enumerate(Base.metadata.sorted_tables)
    }
    rows.sort(
        key=lambda r: (order.get(r.tbl_name, len(order)), r.type != "table", r.name)
    )

    parts = [HEADER.format(date=now().strftime("%d/%m/%Y %H:%M"), revision=revision)]
    for row in rows:
        if row.type == "table":
            parts.append(f"\n-- Table {row.name}")
        parts.append(f"{row.sql.strip()};")
    return "\n".join(parts) + "\n"


def main() -> None:
    with engine.connect() as connection:
        tables = {t.name for t in Base.metadata.sorted_tables}
        existing = set(
            connection.execute(
                text("SELECT name FROM sqlite_master WHERE type = 'table'")
            ).scalars()
        )
        if not tables <= existing:
            sys.exit("Base incomplète : lancez d'abord `uv run alembic upgrade head`.")
        schema = build_schema(connection)

    SCHEMA_PATH.write_text(schema, encoding="utf-8")
    print(f"Schéma écrit dans {Path(SCHEMA_PATH).relative_to(BACKEND_DIR)}")


if __name__ == "__main__":
    main()
