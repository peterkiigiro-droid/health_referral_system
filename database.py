import mysql.connector

def get_connection():
    connection = mysql.connector.connect(
        host="localhost",
        user="root",
        password="MACHARIA!2005peter",
        database="rural_health_referral"
    )

    return connection

if __name__ == "__main__":
    try:
        connection = get_connection()

        print("Database connected successfully!")

        connection.close()

    except mysql.connector.Error as error:
        print("Database connection failed:", error)