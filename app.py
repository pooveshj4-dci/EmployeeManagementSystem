import os
import mysql.connector

from decimal import Decimal, InvalidOperation

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session
)

from db import get_db_connection
from dotenv import load_dotenv
from werkzeug.security import check_password_hash


load_dotenv()

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv("SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise RuntimeError("SECRET_KEY missing in .env")


@app.route("/")
def home():
    return render_template("index.html")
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
@app.route("/leave", methods=["GET", "POST"])
def leave_page():

    message = request.args.get("message", "")
    employees = []
    leave_records = []

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            employee_id = request.form.get("employee_id")
            leave_type = request.form.get("leave_type")
            start_date = request.form.get("start_date")
            end_date = request.form.get("end_date")
            reason = request.form.get("reason", "").strip()

            if not all([
                employee_id, leave_type,
                start_date, end_date
            ]):
                message = "Please fill all required fields."

            elif end_date < start_date:
                message = "End Date must be after Start Date."

            else:
                cursor.execute("""
                    INSERT INTO leaves
                    (employee_id, leave_type, start_date,
                     end_date, reason)
                    VALUES (%s, %s, %s, %s, %s)
                """, (
                    employee_id, leave_type,
                    start_date, end_date, reason
                ))

                connection.commit()
                message = "Leave Application Submitted Successfully!"

        cursor.execute("""
            SELECT employee_id, first_name, last_name
            FROM employees
            ORDER BY first_name
        """)

        employees = cursor.fetchall()

        cursor.execute("""
            SELECT
                l.id,
                l.leave_type,
                l.start_date,
                l.end_date,
                l.reason,
                l.status,
                e.first_name,
                e.last_name
            FROM leaves l
            JOIN employees e
            ON l.employee_id = e.employee_id
            ORDER BY l.id DESC
        """)

        leave_records = cursor.fetchall()

    except mysql.connector.Error:
        if connection and connection.is_connected():
            connection.rollback()

        app.logger.exception("Leave management database error")
        message = "Database Error!"

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return render_template(
        "leave.html",
        employees=employees,
        leave_records=leave_records,
        message=message
    )  
@app.route("/leave/update/<int:leave_id>", methods=["POST"])
def update_leave_status(leave_id):

    status = request.form.get("status")

    if status not in ["Approved", "Rejected"]:
        return "Invalid leave status", 400

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE leaves
            SET status = %s
            WHERE id = %s
            AND status = 'Pending'
        """, (status, leave_id))

        if cursor.rowcount == 1:
            connection.commit()
            message = f"Leave {status} Successfully!"
        else:
            connection.rollback()
            message = "Leave not found or already processed."

        return redirect(
            url_for("leave_page", message=message)
        )

    except mysql.connector.Error:
        if connection and connection.is_connected():
            connection.rollback()

        app.logger.exception("Leave status update failed")
        return "Database Error", 500

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()
@app.route("/payroll", methods=["GET", "POST"])
def payroll_page():

    message = request.args.get("message", "")
    employees = []
    payroll_records = []

    connection = None
    cursor = None

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        if request.method == "POST":

            employee_id = request.form.get("employee_id")
            salary_month = request.form.get("salary_month")
            basic_input = request.form.get("basic_salary", "")
            allowance_input = request.form.get("allowance") or "0"
            deductions_input = request.form.get("deductions") or "0"
            payment_date = request.form.get("payment_date") or None

            if not employee_id or not salary_month or not basic_input:
                message = "Please fill all required fields."

            elif len(salary_month) != 7 or salary_month[4] != "-":
                message = "Please select a valid salary month."

            else:
                try:
                    basic_salary = Decimal(basic_input).quantize(
                        Decimal("0.01")
                    )
                    allowance = Decimal(allowance_input).quantize(
                        Decimal("0.01")
                    )
                    deductions = Decimal(deductions_input).quantize(
                        Decimal("0.01")
                    )

                    if not all(x.is_finite() for x in [
                        basic_salary, allowance, deductions
                    ]):
                        raise InvalidOperation

                    if min(basic_salary, allowance, deductions) < 0:
                        message = "Salary amounts cannot be negative."

                    elif deductions > basic_salary + allowance:
                        message = "Deductions cannot exceed total earnings."

                    else:
                        net_salary = (
                            basic_salary + allowance - deductions
                        )

                        cursor.execute("""
                            SELECT id FROM payroll
                            WHERE employee_id = %s
                            AND salary_month = %s
                        """, (employee_id, salary_month))

                        existing = cursor.fetchone()

                        if existing:
                            message = "Payroll already exists for this month!"

                        else:
                            cursor.execute("""
                                INSERT INTO payroll
                                (
                                    employee_id,
                                    salary_month,
                                    basic_salary,
                                    allowance,
                                    deductions,
                                    net_salary,
                                    payment_date
                                )
                                VALUES (%s, %s, %s, %s, %s, %s, %s)
                            """, (
                                employee_id,
                                salary_month,
                                basic_salary,
                                allowance,
                                deductions,
                                net_salary,
                                payment_date
                            ))

                            connection.commit()
                            message = "Payroll Saved Successfully!"

                except InvalidOperation:
                    message = "Please enter valid salary amounts."

        # Employee List
        cursor.execute("""
            SELECT employee_id, first_name, last_name
            FROM employees
            ORDER BY first_name
        """)

        employees = cursor.fetchall()

        # Payroll History
        cursor.execute("""
            SELECT
                p.id,
                p.salary_month,
                p.basic_salary,
                p.allowance,
                p.deductions,
                p.net_salary,
                p.payment_date,
                e.first_name,
                e.last_name
            FROM payroll p
            JOIN employees e
            ON p.employee_id = e.employee_id
            ORDER BY p.id DESC
        """)

        payroll_records = cursor.fetchall()

    except mysql.connector.Error:
        if connection and connection.is_connected():
            connection.rollback()

        app.logger.exception("Payroll database error")
        message = "Database Error!"

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return render_template(
        "payroll.html",
        employees=employees,
        payroll_records=payroll_records,
        message=message
    )
@app.route("/dashboard")
def dashboard():

    connection = None
    cursor = None

    stats = {
        "employees": 0,
        "departments": 0,
        "attendance": 0,
        "pending_leaves": 0,
        "payroll": 0
    }

    try:
        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute("SELECT COUNT(*) AS total FROM employees")
        stats["employees"] = cursor.fetchone()["total"]

        cursor.execute("SELECT COUNT(*) AS total FROM departments")
        stats["departments"] = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM attendance
            WHERE attendance_date = CURDATE()
        """)
        stats["attendance"] = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM leaves
            WHERE status = 'Pending'
        """)
        stats["pending_leaves"] = cursor.fetchone()["total"]

        cursor.execute("""
            SELECT COALESCE(SUM(net_salary), 0) AS total
            FROM payroll
            WHERE salary_month = DATE_FORMAT(CURDATE(), '%Y-%m')
        """)
        stats["payroll"] = cursor.fetchone()["total"]

    except mysql.connector.Error:
        app.logger.exception("Dashboard database error")

    finally:
        if cursor:
            cursor.close()

        if connection and connection.is_connected():
            connection.close()

    return render_template("dashboard.html", stats=stats)
@app.before_request
def require_login():

    if request.endpoint in ["login", "static"]:
        return None

    if request.endpoint is None:
        return None

    if not session.get("admin_logged_in"):
        return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():

    error = ""

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        admin_username = os.getenv("ADMIN_USERNAME", "")
        password_hash = os.getenv("ADMIN_PASSWORD_HASH", "")

        if (
            admin_username
            and password_hash
            and username == admin_username
            and check_password_hash(password_hash, password)
        ):

            session.clear()
            session["admin_logged_in"] = True
            session["admin_username"] = username

            return redirect(url_for("home"))

        error = "Invalid Username or Password!"

    return render_template(
        "login.html",
        error=error
    )


@app.route("/logout", methods=["POST"])
def logout():

    session.clear()

    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(debug=True)
if __name__ == "__main__":
    app.run(debug=True)