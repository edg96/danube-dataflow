"""
Module responsible for checking the database connection at startup.

Functions:
- main: Check the database connection and print connection details.
"""

from sqlalchemy import text

from app.config import settings
from app.db.postgres import engine


def main() -> None:
    """
    Check the database connection and print connection details.
    """

    safe_url = settings.database_url.split("@")[1] if "@" in settings.database_url else settings.database_url
    print(f"APP_ENV={settings.app_env}")
    print(f"Checking database connection to: @{safe_url}")

    with engine.connect() as connection:
        result = connection.execute(text("select current_database(), current_user, version();"))
        database_name, user_name, version = result.one()

    print(f"Connected database: {database_name}")
    print(f"Connected user: {user_name}")
    print(f"PostgreSQL version: {version}")


if __name__ == "__main__":
    main()
