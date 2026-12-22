from flask import Flask, render_template, request, redirect, url_for
from db import get_db_connection
import mysql.connector

app = Flask(__name__)

@app.route("/")
def home():
    return redirect(url_for("employees_page"))


@app.route("/employees", methods=["GET", "POST"])
def employees_page():

    message = ""

    if request.method == "POST":

        first_name = request.form.get("first_name", "").strip()
        last_name = request.form.get("last_name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        department = request.form.get("department", "").strip()
        job_role = request.form.get("job_role", "").strip()
        hire_date = request.form.get("hire_date") or None

        if not first_name or not email:
            message = "First Name and Email are required."

        else:
            connection = None
            cursor = None

            try:
                connection = get_db_connection()
                cursor = connection.cursor()

                sql = """
                INSERT INTO employees
                (first_name, last_name, email, phone,
                 department, job_role, hire_date)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """

                values = (
                    first_name, last_name, email, phone,
                    department, job_role, hire_date
                )

                cursor.execute(sql, values)
                connection.commit()

                message = "Employee Added Successfully!"

            except mysql.connector.IntegrityError:
                message = "This Email Address Already Exists!"

            except mysql.connector.Error as error:
                print("Database Error:", error)
                message = "Database Error. Please check your connection."

            finally:
                if cursor:
                    cursor.close()
                if connection and connection.is_connected():
                    connection.close()

    search_query = request.args.get("q", "").strip()

    employees = []
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if search_query:
            sql = """
                SELECT * FROM employees
                WHERE first_name LIKE %s
                OR last_name LIKE %s
                OR email LIKE %s
                OR phone LIKE %s
                OR department LIKE %s
                OR job_role LIKE %s
                ORDER BY employee_id DESC
            """

            value = f"%{search_query}%"
            cursor.execute(sql, (value,) * 6)

        else:
            cursor.execute("""
                SELECT * FROM employees
                ORDER BY employee_id DESC
            """)

        employees = cursor.fetchall()

    except mysql.connector.Error as error:
        print("Database Error:", error)
        if not message:
            message = "Unable to load employee records."

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

    return render_template(
        "employees.html",
        employees=employees,
        message=message,
        search_query=search_query
    )

@app.route("/employees/edit/<int:employee_id>", methods=["GET", "POST"])
def edit_employee(employee_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            first_name = request.form.get("first_name", "").strip()
            last_name = request.form.get("last_name", "").strip()
            email = request.form.get("email", "").strip()
            phone = request.form.get("phone", "").strip()
            department = request.form.get("department", "").strip()
            job_role = request.form.get("job_role", "").strip()
            hire_date = request.form.get("hire_date") or None

            if not first_name or not email:
                cursor.execute(
                    "SELECT * FROM employees WHERE employee_id = %s",
                    (employee_id,)
                )
                employee = cursor.fetchone()

                return render_template(
                    "edit_employee.html",
                    employee=employee,
                    message="First Name and Email are required."
                )

            cursor.execute("""
                UPDATE employees
                SET first_name=%s,
                    last_name=%s,
                    email=%s,
                    phone=%s,
                    department=%s,
                    job_role=%s,
                    hire_date=%s
                WHERE employee_id=%s
            """, (
                first_name, last_name, email, phone,
                department, job_role, hire_date, employee_id
            ))

            connection.commit()

            return redirect(url_for("employees_page"))

        cursor.execute(
            "SELECT * FROM employees WHERE employee_id = %s",
            (employee_id,)
        )

        employee = cursor.fetchone()

        if employee is None:
            return "Employee Not Found", 404

        return render_template(
            "edit_employee.html",
            employee=employee,
            message=""
        )

    except mysql.connector.Error as error:
        app.logger.exception("Employee update failed")
        return "Database Error. Check the server terminal.", 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()


@app.route("/employees/delete/<int:employee_id>", methods=["POST"])
def delete_employee(employee_id):

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute(
            "DELETE FROM employees WHERE employee_id = %s",
            (employee_id,)
        )

        connection.commit()

        return redirect(url_for("employees_page"))

    except mysql.connector.IntegrityError:
        return (
            "Cannot delete this employee because attendance, "
            "leave or payroll records are linked to this employee.",
            409
        )

    except mysql.connector.Error:
        app.logger.exception("Employee deletion failed")
        return "Database Error", 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

@app.route("/departments", methods=["GET", "POST"])
def departments_page():

    message = ""
    departments = []
    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":
            name = request.form.get("department_name", "").strip()
            description = request.form.get("description", "").strip()

            if not name:
                message = "Department Name is required."
            else:
                try:
                    cursor.execute("""
                        INSERT INTO departments
                        (department_name, description)
                        VALUES (%s, %s)
                    """, (name, description))

                    connection.commit()
                    message = "Department Added Successfully!"

                except mysql.connector.IntegrityError:
                    message = "Department Already Exists!"

        cursor.execute("""
            SELECT * FROM departments
            ORDER BY department_id DESC
        """)

        departments = cursor.fetchall()

    except mysql.connector.Error:
        app.logger.exception("Department database error")
        message = "Database Error!"

    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()

    return render_template(
        "departments.html",
        departments=departments,
        message=message
    )    
@app.route("/attendance", methods=["GET", "POST"])
def attendance_page():

    message = ""
    employees = []
    records = []

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            employee_id = request.form.get("employee_id")
            action = request.form.get("action")

            if not employee_id:
                message = "Please select an employee."

            elif action == "check_in":

                try:
                    cursor.execute("""
                        INSERT INTO attendance
                        (employee_id, attendance_date, check_in, status)
                        VALUES (%s, CURDATE(), CURTIME(), 'Present')
                    """, (employee_id,))

                    connection.commit()

                    message = "Check-in Recorded Successfully!"

                except mysql.connector.IntegrityError:
                    connection.rollback()
                    message = "Already Checked In Today!"

            elif action == "check_out":

                cursor.execute("""
                    UPDATE attendance
                    SET check_out = CURTIME()
                    WHERE employee_id = %s
                    AND attendance_date = CURDATE()
                    AND check_in IS NOT NULL
                    AND check_out IS NULL
                """, (employee_id,))

                if cursor.rowcount > 0:
                    connection.commit()
                    message = "Check-out Recorded Successfully!"

                else:
                    connection.rollback()

                    cursor.execute("""
                        SELECT check_in, check_out
                        FROM attendance
                        WHERE employee_id = %s
                        AND attendance_date = CURDATE()
                    """, (employee_id,))

                    record = cursor.fetchone()

                    if record is None:
                        message = "Please Check In First!"
                    else:
                        message = "Already Checked Out Today!"

        # Employee List
        cursor.execute("""
            SELECT employee_id, first_name, last_name
            FROM employees
            ORDER BY first_name
        """)

        employees = cursor.fetchall()

        # Attendance History
        cursor.execute("""
            SELECT
                a.id,
                a.attendance_date,
                a.check_in,
                a.check_out,
                a.status,
                e.first_name,
                e.last_name
            FROM attendance a
            JOIN employees e
            ON a.employee_id = e.employee_id
            ORDER BY a.attendance_date DESC, a.id DESC
            LIMIT 50
        """)

        records = cursor.fetchall()

    except mysql.connector.Error:
        connection.rollback() if connection and connection.is_connected() else None
        app.logger.exception("Attendance database error")
        message = "Database Error!"

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return render_template(
        "attendance.html",
        employees=employees,
        records=records,
        message=message
    )    
if __name__ == "__main__":
    app.run(debug=True)