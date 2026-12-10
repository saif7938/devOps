"""Task Manager: a small Flask web application backed by PostgreSQL."""
import os
import time

import psycopg2
from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)

MAX_TITLE_LENGTH = 200


def get_connection():
    """Open a connection to the database server named in the environment."""
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "db"),
        port=os.environ.get("DB_PORT", "5432"),
        dbname=os.environ.get("DB_NAME", "tasks"),
        user=os.environ.get("DB_USER", "tasks"),
        password=os.environ.get("DB_PASSWORD", "tasks_pass"),
        connect_timeout=5,
    )


def run_query(sql, params=None, fetch=False):
    """Run one statement in its own transaction and close the connection."""
    connection = get_connection()
    try:
        with connection, connection.cursor() as cursor:
            cursor.execute(sql, params)
            return cursor.fetchall() if fetch else None
    finally:
        connection.close()


def init_db(retries=30, delay=2):
    """Create the table, waiting for the database server to accept clients."""
    for attempt in range(1, retries + 1):
        try:
            run_query(
                "CREATE TABLE IF NOT EXISTS tasks ("
                "id SERIAL PRIMARY KEY, title VARCHAR(200) NOT NULL)"
            )
            return
        except psycopg2.OperationalError:
            if attempt == retries:
                raise
            time.sleep(delay)


@app.get("/")
def index():
    """List all tasks stored in the database."""
    tasks = run_query("SELECT id, title FROM tasks ORDER BY id", fetch=True)
    return render_template("index.html", tasks=tasks, error=None)


@app.post("/add")
def add_task():
    """Validate and store a new task."""
    title = request.form.get("title", "").strip()
    if not title or len(title) > MAX_TITLE_LENGTH:
        tasks = run_query("SELECT id, title FROM tasks ORDER BY id",
                          fetch=True)
        return render_template("index.html", tasks=tasks,
                               error="Please enter a task title."), 400
    run_query("INSERT INTO tasks (title) VALUES (%s)", (title,))
    return redirect(url_for("index"))


@app.post("/delete/<int:task_id>")
def delete_task(task_id):
    """Remove a task."""
    run_query("DELETE FROM tasks WHERE id = %s", (task_id,))
    return redirect(url_for("index"))


@app.get("/health")
def health():
    """Report whether the application can reach its database."""
    try:
        run_query("SELECT 1", fetch=True)
    except psycopg2.Error:
        return {"status": "error", "database": "unreachable"}, 503
    return {"status": "ok", "database": "connected"}
