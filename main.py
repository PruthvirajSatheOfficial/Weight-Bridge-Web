import os
from fastapi import FastAPI
from sqlalchemy import select, insert
from database import init_db, engine, users
from api import router
from security.authentication import hash_password

app = FastAPI(
    title="Weight Bridge Management System",
    description=(
        "A weighbridge management API with user authentication, "
        "supplier and product management, and two-stage weighing."
    ),
    version="1.0.0",
)


@app.on_event("startup")
def startup():
    init_db()

    username = os.getenv("ADMIN_USERNAME", "admin")
    password = os.getenv("ADMIN_PASSWORD")

    if not password:
        print(
            "WARNING: ADMIN_PASSWORD is not configured. "
            "Create an administrator manually before using the API."
        )
        return

    with engine.begin() as connection:
        existing = connection.execute(
            select(users.c.id).where(
                users.c.username == username
            )
        ).first()

        if existing is None:
            connection.execute(
                insert(users).values(
                    f_name="System",
                    l_name="Administrator",
                    username=username,
                    password=hash_password(password),
                    role="ADMIN",
                )
            )


app.include_router(router)
