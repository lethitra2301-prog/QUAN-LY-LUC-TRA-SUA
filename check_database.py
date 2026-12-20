from app import app
from extensions import db
from sqlalchemy import text

with app.app_context():
    with db.engine.connect() as conn:
        result = conn.execute(text("""
            SELECT
                @@SERVERNAME AS server_name,
                DB_NAME() AS database_name
        """))

        row = result.fetchone()

        print("SERVER:", row.server_name)
        print("DATABASE:", row.database_name)