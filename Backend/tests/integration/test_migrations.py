from alembic import command


def test_models_and_migrations_match(alembic_config, migrated_database):
    # raises an error if a model was changed without writing a migration
    command.check(alembic_config)


def test_migrations_can_be_reverted_and_applied_again(alembic_config, migrated_database):
    command.downgrade(alembic_config, "base")
    command.upgrade(alembic_config, "head")
