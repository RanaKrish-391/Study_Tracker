import sqlite3

conn = sqlite3.connect("studytracker.db")
cursor = conn.cursor()

cursor.execute("""
    SELECT name
    FROM sqlite_master
    WHERE type = 'table'
    AND name NOT LIKE 'sqlite_%'
""")

tables = cursor.fetchall()

for (table,) in tables:
    print(f"\n{'=' * 40}")
    print("TABLE:", table)
    print("=" * 40)

    cursor.execute(f'PRAGMA table_info("{table}")')

    for column in cursor.fetchall():
        print(column)

    cursor.execute(f'PRAGMA foreign_key_list("{table}")')

    foreign_keys = cursor.fetchall()

    if foreign_keys:
        print("Foreign Keys:")
        for key in foreign_keys:
            print(key)

conn.close()