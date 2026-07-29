import sqlite3

connection = sqlite3.connect("workpods.db")

cursor = connection.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (

    username TEXT PRIMARY KEY,
    password TEXT NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    namespace TEXT ,

    role TEXT NOT NULL DEFAULT 'student'

)
""")

connection.commit()
connection.close()

print("Database initialized.")
