
from flask import Flask, render_template, abort, request, redirect, url_for, flash, jsonify
import mysql.connector
from config import DB_CONFIG, SECRET_KEY

app = Flask(__name__)
app.secret_key = SECRET_KEY


# DATABASE CONNECTION
def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


# GET ALL DATABASE TABLES
def get_tables():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES")
    tables = [row[0] for row in cursor.fetchall()]
    cursor.close()
    conn.close()
    return tables


# DASHBOARD
@app.route("/")
def dashboard():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SHOW TABLES")
    tables = [row[0] for row in cursor.fetchall()]

    counts = {}

    for table in tables:
        cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
        counts[table] = cursor.fetchone()[0]

    total_records = sum(counts.values())

    cursor.close()
    conn.close()

    return render_template(
        "dashboard.html",
        tables=tables,
        counts=counts,
        total_records=total_records
    )


# DATABASE TABLE VIEW
@app.route("/table/<table_name>")
def view_table(table_name):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SHOW TABLES")
    tables = [row[0] for row in cursor.fetchall()]

    cursor.close()

    if table_name not in tables:
        conn.close()
        abort(404)

    cursor = conn.cursor(dictionary=True)
    cursor.execute(f"SELECT * FROM `{table_name}` LIMIT 100")

    rows = cursor.fetchall()
    columns = list(rows[0].keys()) if rows else []

    cursor.close()
    conn.close()

    return render_template(
        "table.html",
        table_name=table_name,
        tables=tables,
        rows=rows,
        columns=columns
    )


# ADD MEMBER
@app.route("/members/add", methods=["GET", "POST"])
def add_member():
    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip() or None
        email = request.form.get("email", "").strip() or None
        gender = request.form.get("gender") or None
        dob = request.form.get("date_of_birth") or None
        join_date = request.form.get("join_date")
        status = request.form.get("status") or "Active"

        if not full_name or not join_date:
            flash("Name and Join Date are required.")
            return redirect(url_for("add_member"))

        conn = get_connection()
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO members
                (full_name, phone, email, gender, date_of_birth, join_date, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s)
            """, (
                full_name, phone, email, gender,
                dob, join_date, status
            ))

            conn.commit()
            flash("Member added successfully!")

        except mysql.connector.Error as error:
            conn.rollback()
            flash(f"Database error: {error}")

        finally:
            cursor.close()
            conn.close()

        return redirect(url_for("view_table", table_name="members"))

    return render_template(
        "member_form.html",
        member=None,
        title="Add New Member"
    )


# EDIT MEMBER
@app.route("/members/edit/<int:member_id>", methods=["GET", "POST"])
def edit_member(member_id):

    conn = get_connection()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM members WHERE member_id = %s",
        (member_id,)
    )

    member = cursor.fetchone()

    if not member:
        cursor.close()
        conn.close()
        abort(404)

    if request.method == "POST":

        full_name = request.form.get("full_name", "").strip()
        phone = request.form.get("phone", "").strip() or None
        email = request.form.get("email", "").strip() or None
        gender = request.form.get("gender") or None
        dob = request.form.get("date_of_birth") or None
        join_date = request.form.get("join_date")
        status = request.form.get("status") or "Active"

        if not full_name or not join_date:
            cursor.close()
            conn.close()
            flash("Name and Join Date are required.")
            return redirect(url_for("edit_member", member_id=member_id))

        try:
            cursor.execute("""
                UPDATE members
                SET full_name=%s,
                    phone=%s,
                    email=%s,
                    gender=%s,
                    date_of_birth=%s,
                    join_date=%s,
                    status=%s
                WHERE member_id=%s
            """, (
                full_name, phone, email, gender,
                dob, join_date, status, member_id
            ))

            conn.commit()
            flash("Member updated successfully!")

        except mysql.connector.Error as error:
            conn.rollback()
            flash(f"Database error: {error}")

        finally:
            cursor.close()
            conn.close()

        return redirect(url_for("view_table", table_name="members"))

    cursor.close()
    conn.close()

    return render_template(
        "member_form.html",
        member=member,
        title="Edit Member"
    )


# DELETE MEMBER
@app.route("/members/delete/<int:member_id>", methods=["POST"])
def delete_member(member_id):

    conn = get_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "DELETE FROM members WHERE member_id = %s",
            (member_id,)
        )

        conn.commit()
        flash("Member deleted successfully!")

    except mysql.connector.Error as error:
        conn.rollback()
        flash(f"Cannot delete member: {error}")

    finally:
        cursor.close()
        conn.close()

    return redirect(url_for("view_table", table_name="members"))


# AI ASSISTANT PAGE
@app.route("/ai")
def ai_assistant():
    return render_template("ai.html")


# AI CHATBOT API
@app.route("/ask-ai", methods=["POST"])
def ask_ai():

    data = request.get_json(silent=True) or {}
    question = data.get("question", "").lower().strip()

    if not question:
        return jsonify({"answer": "Please enter a question."})

    responses = {
        "hello": "Hello! Welcome to GymFit AI Assistant. How can I help you?",
        "hi": "Hi! Welcome to GymFit. Ask me anything about your gym.",
        "gym": "GymFit helps manage members, memberships, attendance, payments and equipment.",
        "membership": "You can manage membership records from the Memberships section.",
        "payment": "You can view payment records in the Payments section.",
        "attendance": "You can check gym attendance records in the Attendance section.",
        "member": "Open the Members section to view and manage gym members.",
        "database": "Your GymFit project uses a MySQL database connected through Flask.",
        "python": "Python is the backend programming language used in this project.",
        "flask": "Flask is a Python web framework used to build the GymFit website.",
        "help": "I can help with gym management, members, memberships, payments, attendance and database information.",
        "bye": "Goodbye! Have a great day."
    }

    answer = (
        "I am GymFit Assistant. I can help with gym management, "
        "members, memberships, payments, attendance and database questions. "
        "Please ask me something related to these topics."
    )

    for keyword, reply in responses.items():
        if keyword in question:
            answer = reply
            break

    return jsonify({"answer": answer})


# TEST DATABASE CONNECTION
@app.route("/health")
def health():
    conn = get_connection()
    conn.close()

    return jsonify({
        "status": "connected",
        "database": DB_CONFIG["database"]
    })


# TEST ROUTE
@app.route("/test")
def test():
    return "<h1>Gym Management System Working!</h1>"


# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=True)
