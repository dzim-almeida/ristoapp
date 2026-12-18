from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool

from alembic import context

from src.core.config import get_settings
from src.core.database.base import Base

# Import the models of every module to register them in Base.metadata.
# A module missing here makes autogenerate propose dropping its tables.
import src.modules.auth.database.model  # noqa: F401
import src.modules.inventory.database.model  # noqa: F401
import src.modules.inventory.database.supplier_model  # noqa: F401
import src.modules.recipes.database.model  # noqa: F401
import src.modules.production.database.model  # noqa: F401
import src.modules.operational.database.model  # noqa: F401
import src.modules.sales.database.model  # noqa: F401
import src.modules.stock_count.database.model  # noqa: F401
import src.modules.purchasing.database.model  # noqa: F401

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    # Keep the app loggers alive when migrations run in-process (test suite)
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# Migrations run synchronously: psycopg3 accepts the same postgresql+psycopg://
# URL in sync mode, which also avoids the Windows event loop issue.
config.set_main_option("sqlalchemy.url", get_settings().migrations_database_url)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode (emits SQL without a database connection)."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
