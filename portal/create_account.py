from account_utils import create_student, create_admin

import sqlite3
import subprocess
import os
from getpass import getpass

connection = sqlite3.connect("workpods.db")
connection.row_factory = sqlite3.Row
cursor = connection.cursor()

print("===================================")
print("      Create Workpod Account")
print("===================================")
print()

#
# get UNIQUE username
#

while True:

    username = input("Username: ").strip()

    cursor.execute(
        """
        SELECT 1
        FROM users
        WHERE username = ?
        """,
        (username,),
    )

    if cursor.fetchone():

        print()
        print("Username already exists.")
        print("Please choose another username.\n")

    else:

        break

password = getpass("Password: ")
first_name = input("First name: ").strip()
last_name = input("Last name: ").strip()

print()
print("Account Type")
print("1) Student")
print("2) Administrator")
print()

while True:

    choice = input("Select account type (1 or 2): ")

    if choice == "1":
        role = "student"
        break

    elif choice == "2":
        role = "admin"
        break

    print("Invalid selection.")

#
# ensure only students receive namespaces/workpods
#

if role == "student":

    namespace = create_student(

        username,
        password,
        first_name,
        last_name,

    )

    print()
    print("===================================")
    print(" Student account created!")
    print("===================================")
    print(f"Username : {username}")
    print(f"Name     : {first_name} {last_name}")
    print(f"Namespace: {namespace}")
    print("4 Workpods deployed successfully.")

else:

    create_admin(

        username,
        password,
        first_name,
        last_name,

    )

    print()
    print("===================================")
    print(" Administrator account created!")
    print("===================================")
    print(f"Username : {username}")
    print(f"Name     : {first_name} {last_name}")
    print("No namespace assigned.")
    print("No Workpods deployed.")
