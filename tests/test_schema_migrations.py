from sqlalchemy import create_engine, inspect

from schema_migrations import (
    migrate_inventory_schema,
    migrate_order_schema,
    migrate_user_employee_schema,
)


def test_migrate_user_employee_schema_adds_nullable_column_and_unique_index():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.exec_driver_sql(
            "CREATE TABLE employee (id INTEGER PRIMARY KEY)"
        )
        connection.exec_driver_sql(
            """
            CREATE TABLE user (
                id INTEGER PRIMARY KEY,
                username VARCHAR(50) NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(120) NOT NULL,
                role VARCHAR(20) NOT NULL,
                active BOOLEAN NOT NULL
            )
            """
        )
        connection.exec_driver_sql(
            """
            INSERT INTO user (
                id, username, password_hash, full_name, role, active
            ) VALUES (1, 'legacy', 'hash', 'Legacy User', 'staff', 1)
            """
        )

    migrate_user_employee_schema(engine)
    migrate_user_employee_schema(engine)

    columns = {
        column["name"]
        for column in inspect(engine).get_columns("user")
    }
    assert "employee_id" in columns
    assert any(
        index["name"] == "uq_user_employee_id" and index["unique"]
        for index in inspect(engine).get_indexes("user")
    )
    assert any(
        foreign_key["constrained_columns"] == ["employee_id"]
        and foreign_key["referred_table"] == "employee"
        for foreign_key in inspect(engine).get_foreign_keys("user")
    )
    with engine.connect() as connection:
        assert connection.exec_driver_sql(
            "SELECT employee_id FROM user WHERE id = 1"
        ).scalar_one() is None
    engine.dispose()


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
        connection.exec_driver_sql(
            "CREATE TABLE ingredient_batch (id INTEGER PRIMARY KEY)"
        )
        connection.exec_driver_sql(
            """
            CREATE TABLE order_ingredient_movement (
                id INTEGER PRIMARY KEY,
                order_id INTEGER NOT NULL,
                ingredient_id INTEGER NOT NULL,
                movement_type VARCHAR(10) NOT NULL,
                quantity FLOAT NOT NULL,
                note VARCHAR(255),
                created_at DATETIME NOT NULL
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
    assert "loyalty_points_redeemed" in columns
    assert "loyalty_discount_amount" in columns
    item_columns = {
        column["name"]
        for column in inspect(engine).get_columns("order_item")
    }
    assert "customization" in item_columns
    assert "loyalty_points_redeemed" in columns
    assert "loyalty_discount_amount" in columns
    movement_columns = {
        column["name"]
        for column in inspect(engine).get_columns(
            "order_ingredient_movement"
        )
    }
    assert "ingredient_batch_id" in movement_columns
    assert "cost_amount" in movement_columns
    assert any(
        foreign_key["constrained_columns"] == ["ingredient_batch_id"]
        and foreign_key["referred_table"] == "ingredient_batch"
        for foreign_key in inspect(engine).get_foreign_keys(
            "order_ingredient_movement"
        )
    )
    engine.dispose()
