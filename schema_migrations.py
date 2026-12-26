from sqlalchemy import inspect
from sqlalchemy.schema import CreateColumn

from models import (
    Ingredient,
    ImportSlip,
    OrderDetails,
    OrderIngredientMovement,
    OrderItem,
    User,
)


def migrate_user_employee_schema(engine):
    column = User.__table__.c.employee_id
    table = column.table

    with engine.begin() as connection:
        existing_columns = {
            item["name"]
            for item in inspect(connection).get_columns(
                table.name,
                schema=table.schema,
            )
        }

        if column.name not in existing_columns:
            preparer = connection.dialect.identifier_preparer
            table_name = preparer.quote(table.name)
            definition = str(
                CreateColumn(column).compile(dialect=connection.dialect)
            )
            foreign_key = next(iter(column.foreign_keys), None)
            if foreign_key:
                referenced_table = foreign_key.column.table
                referenced_table_name = preparer.quote(referenced_table.name)
                referenced_column_name = preparer.quote(
                    foreign_key.column.name
                )
                definition += (
                    f" REFERENCES {referenced_table_name}"
                    f" ({referenced_column_name})"
                )

            connection.exec_driver_sql(
                f"ALTER TABLE {table_name} ADD {definition}"
            )

        employee_index = next(
            index
            for index in User.__table__.indexes
            if index.name == "uq_user_employee_id"
        )
        employee_index.create(bind=connection, checkfirst=True)


def migrate_inventory_schema(engine):
    columns = [
        ImportSlip.__table__.c.supplier_id,
        Ingredient.__table__.c.image_filename,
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
            foreign_key = next(iter(column.foreign_keys), None)
            if foreign_key:
                referenced_table = foreign_key.column.table
                referenced_table_name = preparer.quote(referenced_table.name)
                if referenced_table.schema:
                    schema_name = preparer.quote_schema(
                        referenced_table.schema
                    )
                    referenced_table_name = (
                        f"{schema_name}.{referenced_table_name}"
                    )
                referenced_column_name = preparer.quote(
                    foreign_key.column.name
                )
                definition += (
                    f" REFERENCES {referenced_table_name}"
                    f" ({referenced_column_name})"
                )

            connection.exec_driver_sql(
                f"ALTER TABLE {table_name} ADD {definition}"
            )


def migrate_order_schema(engine):
    columns = [
        OrderDetails.__table__.c.guest_name,
        OrderDetails.__table__.c.guest_phone,
        OrderDetails.__table__.c.loyalty_points_redeemed,
        OrderDetails.__table__.c.loyalty_discount_amount,
        OrderItem.__table__.c.customization,
        OrderIngredientMovement.__table__.c.ingredient_batch_id,
        OrderIngredientMovement.__table__.c.cost_amount,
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
            foreign_key = next(iter(column.foreign_keys), None)
            if foreign_key:
                referenced_table = foreign_key.column.table
                referenced_table_name = preparer.quote(referenced_table.name)
                if referenced_table.schema:
                    schema_name = preparer.quote_schema(
                        referenced_table.schema
                    )
                    referenced_table_name = (
                        f"{schema_name}.{referenced_table_name}"
                    )
                referenced_column_name = preparer.quote(
                    foreign_key.column.name
                )
                definition += (
                    f" REFERENCES {referenced_table_name}"
                    f" ({referenced_column_name})"
                )
            connection.exec_driver_sql(
                f"ALTER TABLE {table_name} ADD {definition}"
            )
