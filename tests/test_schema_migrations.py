from sqlalchemy import create_engine, inspect

from schema_migrations import migrate_inventory_schema, migrate_order_schema


def test_migrate_inventory_schema_adds_supplier_id_idempotently():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE supplier (id INTEGER PRIMARY KEY)"
        )
        connection.exec_driver_sql(
            """
            CREATE TABLE ingredient (
                id INTEGER PRIMARY KEY,
                name VARCHAR(120) NOT NULL,
                unit VARCHAR(30) NOT NULL DEFAULT 'kg',
                quantity FLOAT NOT NULL DEFAULT 0,
                min_quantity FLOAT NOT NULL DEFAULT 0
            )
            """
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
    ingredient_columns = {
        column["name"]
        for column in inspect(engine).get_columns("ingredient")
    }
    assert "image_filename" in ingredient_columns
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


def test_migrate_order_schema_adds_guest_contact_columns_idempotently():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            """
            CREATE TABLE order_details (
                id INTEGER PRIMARY KEY,
                order_id INTEGER NOT NULL,
                subtotal INTEGER NOT NULL,
                discount_amount INTEGER NOT NULL DEFAULT 0,
                delivery_address VARCHAR(255),
                payment_method VARCHAR(20) NOT NULL DEFAULT 'cash',
                coupon_id INTEGER,
                coupon_code VARCHAR(30),
                cancel_reason VARCHAR(255)
            )
            """
        )
        connection.exec_driver_sql(
            """
            CREATE TABLE order_item (
                id INTEGER PRIMARY KEY,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                unit_price INTEGER NOT NULL
            )
            """
        )

    migrate_order_schema(engine)
    migrate_order_schema(engine)

    columns = {
        column["name"]
        for column in inspect(engine).get_columns("order_details")
    }
    assert "guest_name" in columns
    assert "guest_phone" in columns
    item_columns = {
        column["name"]
        for column in inspect(engine).get_columns("order_item")
    }
    assert "customization" in item_columns
    engine.dispose()
