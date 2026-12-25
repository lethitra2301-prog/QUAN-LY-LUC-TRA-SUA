from sqlalchemy import create_engine, inspect

from schema_migrations import migrate_inventory_schema


def test_migrate_inventory_schema_adds_supplier_id_idempotently():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE supplier (id INTEGER PRIMARY KEY)"
        )
        connection.exec_driver_sql(
            """
            CREATE TABLE import_slip (
                id INTEGER PRIMARY KEY,
                slip_code VARCHAR(30) NOT NULL,
                total_amount NUMERIC(15, 2) NOT NULL DEFAULT 0,
                note VARCHAR(255),
                created_at DATETIME NOT NULL
            )
            """
        )
        connection.exec_driver_sql(
            """
            INSERT INTO import_slip (
                id, slip_code, total_amount, note, created_at
            ) VALUES (1, 'IS-001', 10, 'legacy', '2026-01-01')
            """
        )

    migrate_inventory_schema(engine)
    migrate_inventory_schema(engine)

    columns = {
        column["name"]
        for column in inspect(engine).get_columns("import_slip")
    }
    assert "supplier_id" in columns
    foreign_keys = inspect(engine).get_foreign_keys("import_slip")
    assert any(
        foreign_key["constrained_columns"] == ["supplier_id"]
        and foreign_key["referred_table"] == "supplier"
        for foreign_key in foreign_keys
    )

    with engine.connect() as connection:
        legacy_slip = connection.exec_driver_sql(
            "SELECT id, supplier_id, note FROM import_slip WHERE id = 1"
        ).one()
    assert legacy_slip == (1, None, "legacy")
    engine.dispose()
