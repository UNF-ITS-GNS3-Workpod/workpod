
import sqlite3

connection = sqlite3.connect("workpods.db")
cursor = connection.cursor()

# Create the users table if it does not exist.
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    username TEXT PRIMARY KEY,
    password TEXT NOT NULL,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    namespace TEXT,
    role TEXT NOT NULL DEFAULT 'student',
    gns3_project_id TEXT
)
""")

# Safely migrate older databases.
columns = {
    row[1]
    for row in cursor.execute("PRAGMA table_info(users)")
}

if "gns3_project_id" not in columns:
    cursor.execute(
        "ALTER TABLE users ADD COLUMN gns3_project_id TEXT"
    )

# One unique subnet per student.
cursor.execute("""
CREATE TABLE IF NOT EXISTS student_networks (
    username TEXT PRIMARY KEY,
    gns3_project_id TEXT NOT NULL UNIQUE,
    subnet_cidr TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
""")

# Persistent IP assignments for each VM.
cursor.execute("""
CREATE TABLE IF NOT EXISTS student_vms (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    gns3_project_id TEXT NOT NULL,
    vm_name TEXT NOT NULL,
    node_id TEXT NOT NULL,
    ip_address TEXT NOT NULL UNIQUE,

    UNIQUE(username, vm_name),
    UNIQUE(gns3_project_id, node_id)
)
""")

connection.commit()
connection.close()

print("Database initialized and networking tables are ready.")
