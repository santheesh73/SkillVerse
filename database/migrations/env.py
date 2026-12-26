from alembic import context

from app.database.repository import Base, Repository
from app.settings import Settings

repository = Repository(Settings().database_url)
with repository.engine.connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
