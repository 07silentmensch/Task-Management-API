from fastapi import FastAPI, HTTPException, status
from task import Task, TaskUpdate, TaskResponse
from database import get_connection
from psycopg.rows import dict_row
from psycopg import sql
from users import UserCreate, UserResponse
from pwdlib import PasswordHash
from psycopg.errors import UniqueViolation

app = FastAPI()
password_hash = PasswordHash.recommended()


@app.get("/users/{user_id}/tasks/", response_model=list[TaskResponse])
def get_user_tasks(user_id: int):

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:

            cursor.execute(
                "SELECT user_id FROM users WHERE user_id = %s;",
                (user_id,)
            )

            user = cursor.fetchone()

            if user is None:
                raise HTTPException(
                    status_code=404,
                    detail="User not found"
                )

            cursor.execute(
                """
                SELECT *
                FROM tasks
                WHERE user_id = %s;
                """,
                (user_id,)
            )

            tasks = cursor.fetchall()

    return tasks


@app.post("/tasks/", response_model=TaskResponse, status_code=201)
def add_task(task: Task):

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:

            cursor.execute(
                "SELECT user_id FROM users WHERE user_id = %s;",
                (task.user_id,)
            )

            user = cursor.fetchone()

            if user is None:
                raise HTTPException(
                    status_code=404,
                    detail="User not found"
                )

            cursor.execute(
                """
                INSERT INTO tasks (title, is_completed, user_id)
                VALUES (%s, %s, %s)
                RETURNING task_id, title, is_completed, user_id;
                """,
                (task.title, task.is_completed, task.user_id)
            )

            created_task = cursor.fetchone()

    return created_task
            

@app.get("/tasks/{id}")
def get_task_by_id(id : int):
    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:
            cursor.execute(
                """ SELECT * FROM tasks
                    WHERE id = %s;""", (id,)
                )

            task = cursor.fetchone()

            if task:
                return task
            else:
                raise HTTPException(status_code=404, detail="Task not found")


@app.delete("/tasks/{task_id}")
def remove_task(task_id: int):
    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM tasks
                WHERE id = %s;
                """,
                (task_id,)
            )

            if cursor.rowcount == 0:
                raise HTTPException(
                    status_code=404,
                    detail="Task not found"
                )

    return {"message": "Task deleted successfully"}


@app.patch("/tasks/{task_id}")
def update_task(task_id: int, task_update: TaskUpdate):

    update_data = task_update.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No fields provided for update"
        )

    allowed_fields = {"title", "is_completed"}

    if not set(update_data).issubset(allowed_fields):
        raise HTTPException(
            status_code=400,
            detail="Invalid update fields"
        )

    set_clause = sql.SQL(", ").join(
        sql.SQL("{} = %s").format(sql.Identifier(field))
        for field in update_data
    )

    query = sql.SQL("""
        UPDATE tasks
        SET {}
        WHERE id = %s
        RETURNING id, title, is_completed;
    """).format(set_clause)

    values = (*update_data.values(), task_id)

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(query, values)

            updated_task = cursor.fetchone()

            if updated_task is None:
                raise HTTPException(
                    status_code=404,
                    detail="Task not found"
                )

            return updated_task


@app.post("/users/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(user: UserCreate):

    hashed_password = password_hash.hash(user.password)

    try:
        with get_connection() as conn:
            with conn.cursor(row_factory=dict_row) as cursor:

                cursor.execute(
                    """
                    INSERT INTO users (username, email, password_hash)
                    VALUES (%s, %s, %s)
                    RETURNING user_id, username, email;
                    """,
                    (user.username, user.email, hashed_password)
                )

                created_user = cursor.fetchone()

        return created_user

    except UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )


@app.get("/users/", response_model=list[UserResponse])
def get_users():

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:

            cursor.execute("""
                SELECT user_id, username, email
                FROM users;
            """)

            users = cursor.fetchall()

    return users


@app.get("/users/{user_id}", response_model=UserResponse)
def get_user(user_id: int):

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:

            cursor.execute(
                """
                SELECT user_id, username, email
                FROM users
                WHERE user_id = %s;
                """,
                (user_id,)
            )

            user = cursor.fetchone()

            if user is None:
                raise HTTPException(
                    status_code=404,
                    detail="User not found"
                )

    return user




@app.get("/tasks/details/")
def get_task_details():

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:

            cursor.execute("""
                SELECT
                    users.username,
                    tasks.title,
                    tasks.is_completed
                FROM tasks
                INNER JOIN users
                ON tasks.user_id = users.user_id
                ORDER BY users.username ASC;
            """)

            tasks = cursor.fetchall()

    return tasks



@app.get("/users/tasks/")
def get_users_with_tasks():

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:

            cursor.execute("""
                SELECT
                    users.username,
                    users.user_id,
                    tasks.task_id AS task_id,
                    tasks.title
                FROM users
                LEFT JOIN tasks
                ON users.user_id = tasks.user_id;
            """)

            result = cursor.fetchall()

    return result




@app.get("/users/task-counts/")
def get_task_counts():

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:

            cursor.execute("""
                SELECT
                    users.user_id,
                    users.username,
                    COUNT(tasks.task_id) AS total_tasks
                FROM users
                LEFT JOIN tasks
                ON users.user_id = tasks.user_id
                GROUP BY users.user_id, users.username;
            """)

            result = cursor.fetchall()

    return result




@app.get("/users/task-statistics/")
def get_task_statistics():

    with get_connection() as conn:
        with conn.cursor(row_factory=dict_row) as cursor:

            cursor.execute("""
                SELECT
                    users.username,

                    SUM(
                        CASE
                            WHEN tasks.is_completed = TRUE THEN 1
                            ELSE 0
                        END
                    ) AS completed_tasks,

                    SUM(
                        CASE
                            WHEN tasks.is_completed = FALSE THEN 1
                            ELSE 0
                        END
                    ) AS pending_tasks

                FROM users

                LEFT JOIN tasks
                ON users.user_id = tasks.user_id

                GROUP BY users.user_id, users.username;
            """)

            result = cursor.fetchall()

    return result