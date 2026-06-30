import logging
import os

from alembic import context
from sqlalchemy import engine_from_config
from sqlalchemy import pool

from app.sustainability.models.essential_topic import *
from app.sustainability.models.risk_management import *
from app.sustainability.models.smart_goals import *
from app.sustainability.models.pdca import *
from app.sustainability.models.pyramid import *
from app.sustainability.models.balanced_scorecard import *
from app.sustainability.models.pre_check import *
from app.topics.models.topics import *
from app.ratings.models.rating import *
from app.iros.models.iros import *
from app.matrix.models.matrix import *
from app.topics.models.chosen_type import *
from app.preparation.models.preparation import *
from app.preparation.models.stakeholder import *
from app.elearning.models.elearning import *
from app.preparation.models.swot import *

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config


def get_url():
    return config.get_main_option("sqlalchemy.url") or os.getenv("DB_URL")


logger = logging.getLogger('alembic.runtime.migration')

# add your model's MetaData object here
# for 'autogenerate' support
# from myapp import mymodel
# target_metadata = mymodel.Base.metadata
# target_metadata = None
target_metadata = SQLModel.metadata


# other values from the config, defined by the needs of env.py,
# can be acquired:
# my_important_option = config.get_main_option("my_important_option")
# ... etc.


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    This configures the context with just a URL
    and not an Engine, though an Engine is acceptable
    here as well.  By skipping the Engine creation
    we don't even need a DBAPI to be available.

    Calls to context.execute() here emit the given string to the
    script output.

    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode.

    In this scenario we need to create an Engine
    and associate a connection with the context.

    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
