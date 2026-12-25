from sqlalchemy import inspect
from sqlalchemy.schema import CreateColumn

from models import OrderDetails, OrderItem


def migrate_order_schema(engine):
    columns = [
        OrderDetails.__table__.c.guest_name,
        OrderDetails.__table__.c.guest_phone,
        OrderItem.__table__.c.customization,
    ]

    with engine.begin() as connection:
        for column in columns:
            table = column.table
            existing_columns = {
                item["name"]
                for item in inspect(connection).get_columns(
                    table.name,
                    schema=table.schema,
                )
            }

            if column.name in existing_columns:
                continue

            preparer = connection.dialect.identifier_preparer
            table_name = preparer.quote(table.name)
            if table.schema:
                schema_name = preparer.quote_schema(table.schema)
                table_name = f"{schema_name}.{table_name}"
            definition = str(
                CreateColumn(column).compile(dialect=connection.dialect)
            )
            connection.exec_driver_sql(
                f"ALTER TABLE {table_name} ADD {definition}"
            )
