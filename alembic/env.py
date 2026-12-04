
from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

import app.models
from app.core.config import settings
from app.db.base import Base


config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def get_database_url():
    database = context.get_x_argument(as_dictionary=True).get("db", "dev")

    if database == "dev":
        return settings.database_url

    if database == "test":
        if settings.test_database_url.database == settings.database_url.database:
            raise ValueError("Development and test databases must be different")

        return settings.test_database_url

    raise ValueError("Database must be 'dev' or 'test'")


def run_migrations_offline():
    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"}
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    engine = create_engine(
        get_database_url(),
        poolclass=pool.NullPool,
        isolation_level="READ COMMITTED"
    )

    try:
        with engine.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata
            )

            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
