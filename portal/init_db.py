import sqlite3

connection = sqlite3.connect("workpods.db")

cursor = connection.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (

    username TEXT PRIMARY KEY,

    password TEXT NOT NULL

)
""")

cursor.execute("""
INSERT OR IGNORE INTO users
VALUES ('danielle', 'workpods')
""")

connection.commit()
connection.close()

print("Database initialized.")
