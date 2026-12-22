from db import get_db_connection
import mysql.connector

try:
    connection = get_db_connection()

    if connection.is_connected():
        print("MySQL Database Connected Successfully!")

        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")

        result = cursor.fetchone()
        print("Database Name:", result[0])

        cursor.close()
        connection.close()

except mysql.connector.Error as error:
    print("Database Connection Failed:", error)