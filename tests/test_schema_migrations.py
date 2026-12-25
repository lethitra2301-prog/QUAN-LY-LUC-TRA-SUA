from sqlalchemy import create_engine, inspect

from schema_migrations import migrate_order_schema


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

    migrate_order_schema(engine)
    migrate_order_schema(engine)

    columns = {
        column["name"]
        for column in inspect(engine).get_columns("order_details")
    }
    assert "guest_name" in columns
    assert "guest_phone" in columns
    engine.dispose()
