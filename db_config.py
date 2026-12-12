import mysql.connector

# Database Connection Details
def get_database_connection():
    connection = mysql.connector.connect(
        host="gateway01.ap-southeast-1.prod.aws.tidbcloud.com",
        user="3E9j1oWGidvPN67.root",
        password="4eubQcC6OuHpgBe8",
        database="student_task_manager",
        port=4000,
        buffered=True
    )
    return connection