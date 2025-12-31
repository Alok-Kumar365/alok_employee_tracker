"""
Database utility helpers
"""
import os
from mysql.connector import Error
from db_config import DB_CONFIG


def ensure_schema(connection):
    """Ensure required tables exist; if not, run the pre-DELIMITER portion of create_tables.sql.

    This function only runs the portion of `create_tables.sql` before any `DELIMITER`
    directives because the Python MySQL connector cannot process `DELIMITER`/stored
    procedure blocks. Run the full SQL file via the mysql client for complete
    setup (procedures, triggers, views).
    """
    if connection is None:
        return
    cursor = connection.cursor()
    try:
        db = DB_CONFIG.get('database')
        check_q = "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = %s AND table_name = %s"
        cursor.execute(check_q, (db, 'employee_demographics'))
        exists = cursor.fetchone()[0]
        if exists:
            return

        print("Schema not found: creating tables from create_tables.sql (procedures/triggers skipped).")
        sql_path = os.path.join(os.path.dirname(__file__), 'create_tables.sql')
        if not os.path.exists(sql_path):
            print(f"create_tables.sql not found at {sql_path}; please run the DB setup manually.")
            return

        with open(sql_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Remove any markdown fences if present and split out client-only DELIMITER sections
        content = content.replace('```sql', '').replace('```', '')
        lines = content.splitlines()
        pre_delim_lines = []
        for line in lines:
            if line.strip().upper().startswith('DELIMITER'):
                break
            pre_delim_lines.append(line)

        sql_to_run = "\n".join(pre_delim_lines).strip()
        if not sql_to_run:
            print('No executable SQL found before DELIMITER; please run create_tables.sql using the mysql client.')
            return

        # Execute the SQL by splitting statements on semicolons
        statements = [s.strip() for s in sql_to_run.split(';') if s.strip()]
        for stmt in statements:
            cursor.execute(stmt)
        connection.commit()
        print('Basic schema created (procedures/triggers/views after DELIMITER were skipped).')

    except Error as e:
        print(f"Error creating schema: {e}")
    finally:
        cursor.close()
