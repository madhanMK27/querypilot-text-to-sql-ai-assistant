"""
SQL safety and execution module.

Responsibilities:
1. Validate generated SQL.
2. Allow only read-only queries.
3. Execute SQL using SQLite.
4. Return query results.
5. Detect SQL execution errors.
"""

import re
import sqlite3

from database import get_readonly_connection


# --------------------------------------------------
# STEP 1: CUSTOM ERROR CLASSES
# --------------------------------------------------

class SQLSafetyError(Exception):
    """Raised when a query is not permitted."""
    pass


class SQLExecutionError(Exception):
    """Raised when a permitted query fails to execute."""

    def __init__(self, message, sql):
        super().__init__(message)
        self.sql = sql


# --------------------------------------------------
# STEP 2: READ THE FIRST SQL KEYWORD
# --------------------------------------------------

def get_first_sql_keyword(sql):
    """
    Ignore comments at the beginning and identify
    the first SQL keyword.
    """

    text = sql.lstrip()

    while True:

        if text.startswith("--"):

            newline_position = text.find("\n")

            if newline_position == -1:
                return ""

            text = text[newline_position + 1:].lstrip()

        elif text.startswith("/*"):

            end_position = text.find("*/")

            if end_position == -1:
                return ""

            text = text[end_position + 2:].lstrip()

        else:
            break

    match = re.match(r"[A-Za-z]+", text)

    if not match:
        return ""

    return match.group(0).upper()


# --------------------------------------------------
# STEP 3: SQL AUTHORIZER
# --------------------------------------------------

def sql_authorizer(action, arg1, arg2, database_name, trigger_name):
    """
    Allow only read operations.

    SQLite calls this function whenever a query
    attempts a database operation.
    """

    allowed_actions = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION
    }

    # Allow recursive SELECT queries if supported
    recursive_action = getattr(
        sqlite3,
        "SQLITE_RECURSIVE",
        None
    )

    if recursive_action is not None:
        allowed_actions.add(recursive_action)

    # Prevent loading external SQLite extensions
    if action == sqlite3.SQLITE_FUNCTION:

        function_name = (arg2 or arg1 or "").lower()

        if function_name == "load_extension":
            return sqlite3.SQLITE_DENY

    if action in allowed_actions:
        return sqlite3.SQLITE_OK

    # Block every other database operation
    return sqlite3.SQLITE_DENY


# --------------------------------------------------
# STEP 4: EXECUTE READ-ONLY SQL
# --------------------------------------------------

def execute_readonly_query(sql, max_rows=100):

    # Check query type
    if not isinstance(sql, str) or not sql.strip():
        raise SQLSafetyError("SQL query cannot be empty.")

    if len(sql) > 20000:
        raise SQLSafetyError("SQL query is too long.")

    # Check row limit
    if (
        isinstance(max_rows, bool)
        or not isinstance(max_rows, int)
        or max_rows < 1
    ):
        raise ValueError("max_rows must be a positive integer.")

    # Identify first SQL keyword
    keyword = get_first_sql_keyword(sql)

    # Only SELECT and WITH queries are permitted
    if keyword not in ("SELECT", "WITH"):

        raise SQLSafetyError(
            "Only SELECT and WITH queries are permitted."
        )

    connection = None

    try:

        # Connect to SQLite in read-only mode
        connection = get_readonly_connection()

        # Enable SQLite query-only protection
        connection.execute("PRAGMA query_only = ON")

        # Register the database authorizer
        connection.set_authorizer(sql_authorizer)

        # Execute the SQL query
        cursor = connection.execute(sql)

        # Get column names
        columns = [
            description[0]
            for description in (cursor.description or [])
        ]

        if not columns:
            raise SQLSafetyError(
                "The query did not return a result set."
            )

        # Retrieve at most max_rows + 1 records.
        # The extra record tells us whether results were truncated.
        fetched_rows = cursor.fetchmany(max_rows + 1)

        truncated = len(fetched_rows) > max_rows

        # Keep only the permitted number of results
        fetched_rows = fetched_rows[:max_rows]

        # Convert database rows into dictionaries
        rows = [
            dict(row)
            for row in fetched_rows
        ]

        return {
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "truncated": truncated
        }

    except SQLSafetyError:
        raise

    except sqlite3.Error as error:

        error_message = str(error)

        # Identify operations blocked by SQLite
        if (
            "not authorized" in error_message.lower()
            or "readonly" in error_message.lower()
        ):

            raise SQLSafetyError(
                "SQLite blocked this operation. "
                "Only read-only queries are permitted."
            ) from error

        # Return normal SQL errors to the AI engine
        raise SQLExecutionError(
            error_message,
            sql
        ) from error

    finally:

        # Always close the connection
        if connection is not None:
            connection.close()