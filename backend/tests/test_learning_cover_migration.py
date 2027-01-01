import importlib.util
from pathlib import Path
from alembic.migration import MigrationContext
from alembic.operations import Operations
import sqlalchemy as sa


def test_cover_migration_preserves_legacy_rows(monkeypatch):
    path = Path(__file__).resolve().parents[1]/'alembic/versions/20261230_07_add_learning_cover_metadata.py'
    spec = importlib.util.spec_from_file_location('cover_migration', path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    engine = sa.create_engine('sqlite://')
    with engine.begin() as connection:
        connection.execute(sa.text('CREATE TABLE learning_lessons (id INTEGER PRIMARY KEY, title TEXT NOT NULL)'))
        connection.execute(sa.text("INSERT INTO learning_lessons VALUES (1, 'Legacy lesson')"))
        monkeypatch.setattr(migration, 'op', Operations(MigrationContext.configure(connection)))
        migration.upgrade()
        assert connection.execute(sa.text('SELECT title, cover_metadata FROM learning_lessons')).one() == ('Legacy lesson', None)
        migration.downgrade()
        assert connection.execute(sa.text('SELECT title FROM learning_lessons')).scalar_one() == 'Legacy lesson'
        assert 'cover_metadata' not in {column['name'] for column in sa.inspect(connection).get_columns('learning_lessons')}
