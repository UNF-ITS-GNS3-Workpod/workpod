import sqlite3

connection = sqlite3.connect("workpods.db")

cursor = connection.cursor()

cursor.execute(
    """
    INSERT INTO users (username, password)
    VALUES (?, ?)
    """,
    ("dani", "test"),
)

connection.commit()

connection.close()

print("User added.")
