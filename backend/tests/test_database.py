from pathlib import Path

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import CheckConstraint, Column, ForeignKey, Integer, MetaData, Table, text
from sqlalchemy.orm import Session

from app.db import NAMING_CONVENTION

ALEMBIC_INI = Path(__file__).resolve().parents[1] / "alembic.ini"


def test_pg_trgm_is_enabled(session: Session) -> None:
    assert session.scalar(text("SELECT similarity('andersen', 'andersen')")) == 1


def test_migrations_upgrade_and_downgrade(test_db_url: str) -> None:
    config = Config(ALEMBIC_INI)
    config.set_main_option("sqlalchemy.url", test_db_url.replace("%", "%%"))
    assert len(ScriptDirectory.from_config(config).get_heads()) <= 1
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")


def test_constraints_get_stable_names() -> None:
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    Table("parent", metadata, Column("id", Integer, primary_key=True))
    child = Table(
        "child",
        metadata,
        Column("id", Integer, primary_key=True),
        Column("parent_id", ForeignKey("parent.id"), unique=True, index=True),
        CheckConstraint("id > 0", name="id_positive"),
    )
    names = {str(c.name) for c in child.constraints} | {str(i.name) for i in child.indexes}
    assert {"pk_child", "fk_child_parent_id_parent", "ck_child_id_positive"} <= names
    assert "ix_child_parent_id" in names
