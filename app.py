from datetime import date, datetime, time, timedelta

from decimal import Decimal

from typing import Any, Dict, List, Set, Tuple

from flask import Flask, request, render_template, redirect, session

from db_config import get_database_connection

# Create Flask Application
app = Flask(__name__)

app.secret_key = "student_management_secret_key"


# Require login for all routes except login, logout, and static files
@app.before_request
def require_login():
    allowed_endpoints = {"login", "logout", "static"}
    if request.endpoint not in allowed_endpoints and "user_id" not in session:
        return redirect("/login")


# Login Page
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["user_name"]
        password = request.form["password"]

        connection = get_database_connection()
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT * FROM users
            WHERE username = %s AND password = %s
        """
        cursor.execute(query, (username, password))
        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user:
            session['user_id'] = user['user_id']
            session['full_name'] = user['full_name']

            return redirect("/")

        else:

            return render_template(
                "login.html",
                error="Invalid username or password"
            )

    return render_template("login.html", error=None)


# Dashboard Page (Home Page)
@app.route("/")
def home():

    # check user login
    if 'user_id' not in session:

        return redirect('/')

    connection = get_database_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM students")
    total_students = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM tasks")
    total_tasks = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM attendance")
    total_attendance = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM student_tasks")
    total_assignments = cursor.fetchone()[0]

    cursor.close()
    connection.close()

    return render_template(
        "index.html",
        total_students=total_students,
        total_tasks=total_tasks,
        total_attendance=total_attendance,
        total_assignments=total_assignments
    )


# Add Student Page
@app.route("/add_student/", methods=["GET", "POST"])
def add_student():

    # check user login
    if 'user_id' not in session:
    
            return redirect('/')
        
    if request.method == "POST":
        first_name = request.form["first_name"]
        last_name = request.form["last_name"]
        gender = request.form["gender"]
        mobile_number = request.form["mobile_number"]
        email = request.form["email"]
        course_name = request.form["course_name"]

        connection = get_database_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO students
            (first_name, last_name, gender, mobile_number, email, course_name)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (
            first_name, last_name, gender,
            mobile_number, email, course_name
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect("/students")

    return render_template("add_student.html")


# View Students
@app.route("/students")
def students():

    # check user login
    if 'user_id' not in session:
        
        return redirect('/')
    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("SELECT * FROM students ORDER BY student_id DESC")
    student_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("students.html", students=student_list)


# Edit Student
@app.route("/edit_student/<int:student_id>/", methods=["GET", "POST"])
def edit_student(student_id):

    # check user login
    if 'user_id' not in session:
            
        return redirect('/')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        first_name = request.form["first_name"]
        last_name = request.form["last_name"]
        gender = request.form["gender"]
        mobile_number = request.form["mobile_number"]
        email = request.form["email"]
        course_name = request.form["course_name"]

        cursor.execute("""
            UPDATE students
            SET first_name = %s,
                last_name = %s,
                gender = %s,
                mobile_number = %s,
                email = %s,
                course_name = %s
            WHERE student_id = %s
        """, (
            first_name, last_name, gender,
            mobile_number, email, course_name, student_id
        ))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect("/students")

    cursor.execute(
        "SELECT * FROM students WHERE student_id = %s",
        (student_id,)
    )
    student_data = cursor.fetchone()

    cursor.close()
    connection.close()

    return render_template("edit_student.html", student=student_data)


# Delete Student (deletes child records first to avoid foreign key errors)
@app.route("/delete_student/<int:student_id>/")
def delete_student(student_id):

    # check user login
    if 'user_id' not in session:
            
        return redirect('/')
        
    connection = get_database_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "DELETE FROM student_tasks WHERE student_id = %s",
            (student_id,)
        )
        cursor.execute(
            "DELETE FROM attendance WHERE student_id = %s",
            (student_id,)
        )
        cursor.execute(
            "DELETE FROM students WHERE student_id = %s",
            (student_id,)
        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()
        connection.close()

    return redirect("/students")


# Mark Attendance
@app.route("/attendance", methods=["GET", "POST"])
def attendance():

    # check user login
    if 'user_id' not in session:
        
        return redirect('/')
    
    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == "POST":
        student_id = request.form["student_id"]
        attendance_date = request.form["attendance_date"]
        status = request.form["status"]
        remarks = request.form["remarks"]

        cursor.execute("""
            INSERT INTO attendance
            (student_id, attendance_date, attendance_status, remarks)
            VALUES (%s, %s, %s, %s)
        """, (student_id, attendance_date, status, remarks))

        connection.commit()
        cursor.close()
        connection.close()

        return redirect("/attendance_report")

    cursor.execute("""
        SELECT student_id, first_name, last_name
        FROM students
        ORDER BY first_name
    """)
    student_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("attendance.html", student=student_list)


# Attendance Report
@app.route("/attendance_report")
def attendance_report():

    # check user login
    if 'user_id' not in session:
            
        return redirect('/')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            attendance.attendance_id,
            students.first_name,
            students.last_name,
            students.course_name,
            attendance.attendance_date,
            attendance.attendance_status AS status,
            attendance.remarks
        FROM attendance
        JOIN students
            ON attendance.student_id = students.student_id
        ORDER BY attendance.attendance_date DESC
    """)
    attendance_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "attendance_report.html",
        attendance_records=attendance_records
    )


# Add Task
@app.route("/add_task", methods=["GET", "POST"])
def add_task():

    # check user login
    if 'user_id' not in session:
            
        return redirect('/')

    if request.method == "POST":
        task_name = request.form["task_name"]
        task_description = request.form["task_description"]
        due_date = request.form["due_date"]
        maximum_marks = request.form["maximum_marks"]

        connection = get_database_connection()
        cursor = connection.cursor()

        query = """
            INSERT INTO tasks
            (task_name, task_description, due_date, maximum_marks)
            VALUES (%s, %s, %s, %s)
        """
        cursor.execute(
            query,
            (task_name, task_description, due_date, maximum_marks)
        )

        connection.commit()
        cursor.close()
        connection.close()

        return redirect("/tasks")

    return render_template("add_task.html")


# View Tasks
@app.route("/tasks")
def tasks():

    # check user login
    if 'user_id' not in session:
                
        return redirect('/')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT *
        FROM tasks
        ORDER BY task_id DESC
    """
    cursor.execute(query)
    task_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template("tasks.html", tasks=task_list)


# Assign Task to Student
@app.route("/assign_task", methods=["GET", "POST"])
def assign_task():

    # check user login
    if 'user_id' not in session:
            
        return redirect('/')

    if request.method == "POST":
        student_id = request.form["student_id"]
        task_id = request.form["task_id"]
        submission_status = request.form["submission_status"]
        marks_obtained = request.form["marks_obtained"]
        remarks = request.form["remarks"]
        submission_date = date.today()

        connection = get_database_connection()
        cursor = connection.cursor()

        query = """
            INSERT INTO student_tasks
            (
                student_id,
                task_id,
                submission_status,
                marks_obtained,
                remarks,
                submission_date
            )
            VALUES (%s, %s, %s, %s, %s, %s)
        """
        cursor.execute(
            query,
            (
                student_id,
                task_id,
                submission_status,
                marks_obtained,
                remarks,
                submission_date
            )
        )

        connection.commit()
        cursor.close()
        connection.close()

        return redirect("/student_tasks")

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute("""
        SELECT * FROM students
        ORDER BY first_name ASC
    """)
    students_list = cursor.fetchall()

    cursor.execute("""
        SELECT task_id, task_name
        FROM tasks
    """)
    tasks_list = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "assign_task.html",
        students=students_list,
        tasks=tasks_list
    )


# Student Tasks Report Page
@app.route("/student_tasks")
def student_tasks():

    # check user login
    if 'user_id' not in session:
                
        return redirect('/')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            student_tasks.student_task_id,
            student_tasks.submission_status,
            student_tasks.marks_obtained,
            student_tasks.submission_date,
            student_tasks.remarks,
            students.first_name,
            students.last_name,
            tasks.task_name,
            tasks.maximum_marks
        FROM student_tasks
        INNER JOIN students
            ON student_tasks.student_id = students.student_id
        INNER JOIN tasks
            ON student_tasks.task_id = tasks.task_id
        ORDER BY student_tasks.student_task_id DESC
    """
    cursor.execute(query)
    task_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "student_tasks.html",
        student_tasks=task_records
    )


# Attendance Summary Report
@app.route("/attendance_summary")
def attendance_summary():

    # check user login
    if 'user_id' not in session:
            
        return redirect('/')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            attendance_date,
            COUNT(attendance_id) AS total_records,
            SUM(
                CASE
                    WHEN attendance_status = 'Present'
                    THEN 1
                    ELSE 0
                END
            ) AS total_present,
            SUM(
                CASE
                    WHEN attendance_status = 'Absent'
                    THEN 1
                    ELSE 0
                END
            ) AS total_absent,
            SUM(
                CASE
                    WHEN attendance_status = 'Leave'
                    THEN 1
                    ELSE 0
                END
            ) AS total_leave
        FROM attendance
        GROUP BY attendance_date
        ORDER BY attendance_date DESC
    """
    cursor.execute(query)
    attendance_summary_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "attendance_summary.html",
        attendance_summary_records=attendance_summary_records
    )


# Performance Report Page
@app.route("/performance_report")
def performance_report():

    # check user login
    if 'user_id' not in session:
            
        return redirect('/')

    connection = get_database_connection()
    cursor = connection.cursor(dictionary=True)

    query = """
        SELECT
            students.student_id,
            students.first_name,
            students.last_name,
            students.course_name,
            COUNT(student_tasks.student_task_id) AS total_tasks,
            SUM(student_tasks.marks_obtained) AS total_marks,
            AVG(student_tasks.marks_obtained) AS average_marks,
            SUM(
                CASE
                    WHEN student_tasks.submission_status = 'Submitted'
                    THEN 1
                    ELSE 0
                END
            ) AS submitted_tasks
        FROM students
        LEFT JOIN student_tasks
            ON students.student_id = student_tasks.student_id
        GROUP BY
            students.student_id,
            students.first_name,
            students.last_name,
            students.course_name
        ORDER BY total_marks DESC
    """
    cursor.execute(query)
    performance_report_records = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template(
        "performance_report.html",
        performance_report_records=performance_report_records
    )


# Logout
@app.route("/logout")
def logout():

    # check user login
    if 'user_id' not in session:
            
        return redirect('/')

    session.clear()
    return redirect("/login")


# Run Flask Application
if __name__ == "__main__":
    app.run(debug=True)