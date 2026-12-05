
"""
Gemini AI engine for the Text-to-SQL Assistant.

Responsibilities:
1. Load the Gemini API key.
2. Read the SQLite database schema.
3. Send the user's question and schema to Gemini.
4. Receive and clean the generated SQL query.
"""

import os
import re
from pathlib import Path

from dotenv import load_dotenv
from google import genai

from database import get_schema_text

from sql_safety import (
    execute_readonly_query,
    SQLExecutionError,
    SQLSafetyError
)


# --------------------------------------------------
# STEP 1: LOAD PROJECT CONFIGURATION
# --------------------------------------------------

# Get the main project folder
BASE_DIR = Path(__file__).resolve().parent

# Load environment variables from .env
load_dotenv(BASE_DIR / ".env")

# Read Gemini model name
MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.1-flash-lite"
)


# --------------------------------------------------
# STEP 2: CREATE A CUSTOM ERROR
# --------------------------------------------------

class AIEngineError(Exception):
    """Custom error for Gemini AI operations."""
    pass


# --------------------------------------------------
# STEP 3: CONNECT TO GEMINI
# --------------------------------------------------

def get_gemini_client():

    # Read API key from .env
    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    # Check whether API key is available
    if not api_key or api_key == "PASTE_YOUR_ACTUAL_API_KEY_HERE":
        raise AIEngineError(
            "Gemini API key is missing. "
            "Check your .env file."
        )

    # Create Gemini API client
    client = genai.Client(
        api_key=api_key
    )

    return client


# --------------------------------------------------
# STEP 4: DEFINE GEMINI INSTRUCTIONS
# --------------------------------------------------

SYSTEM_INSTRUCTION = """
You are an expert Text-to-SQL assistant.

Your responsibility is to convert natural language
questions into valid SQLite SQL queries.

Follow these rules carefully:

1. Use only SQLite SQL syntax.

2. Use only the tables and columns provided
   in the database schema.

3. Generate exactly one SQL statement.

4. Only generate read-only SELECT queries or
   WITH queries that return results using SELECT.

5. Never generate INSERT, UPDATE, DELETE,
   DROP, ALTER, CREATE, REPLACE, ATTACH or PRAGMA.

6. Use correct JOIN conditions when multiple
   tables are required.

7. Use the actual column names from the schema.

8. Do not invent table names or column names.

9. Use appropriate WHERE, GROUP BY,
   ORDER BY and aggregate functions.

10. For requests asking for a limited number
    of results, use SQLite LIMIT.

11. Use appropriate aliases for calculated columns.

12. Do not provide explanations, descriptions
    or markdown formatting.

13. Return only the SQL query.

14. If the requested information cannot be found
    using the supplied schema, return CANNOT_ANSWER.

15. For text comparisons in WHERE conditions,
    use case-insensitive matching unless the
    user specifically requests case-sensitive
    matching. Prefer LOWER(column) = LOWER('value').

16. For status, city and category filters,
    do not assume the capitalization of stored
    text values.
"""


# --------------------------------------------------
# STEP 5: CLEAN GEMINI RESPONSE
# --------------------------------------------------

def clean_sql_response(response_text):

    if not response_text:
        raise AIEngineError(
            "Gemini returned an empty response."
        )

    sql = response_text.strip()

    # Remove markdown SQL code fences if present
    if sql.startswith("```"):

        sql = re.sub(
            r"^```(?:sql)?\s*",
            "",
            sql,
            flags=re.IGNORECASE
        )

        sql = re.sub(
            r"\s*```$",
            "",
            sql
        )

    sql = sql.strip()

    # Check whether Gemini could answer
    if sql.upper() == "CANNOT_ANSWER":
        raise AIEngineError(
            "The question cannot be answered "
            "using the available database tables."
        )

    # Check that the response looks like SQL
    if not re.match(
        r"^(SELECT|WITH)\b",
        sql,
        flags=re.IGNORECASE
    ):
        raise AIEngineError(
            "Gemini did not return a valid "
            "SELECT or WITH query."
        )

    return sql


# --------------------------------------------------
# STEP 6: GENERATE SQL FROM NATURAL LANGUAGE
# --------------------------------------------------

def generate_sql(question):

    # Check user question
    if not isinstance(question, str):

        raise AIEngineError(
            "Question must be text."
        )

    question = question.strip()

    if not question:
        raise AIEngineError(
            "Please enter a question."
        )

    if len(question) > 1000:
        raise AIEngineError(
            "Question is too long. "
            "Please enter a shorter question."
        )

    # Read actual database structure
    schema = get_schema_text()

    if not schema:
        raise AIEngineError(
            "Database schema could not be loaded."
        )

    # Create the prompt for Gemini
    prompt = f"""
DATABASE SCHEMA:

{schema}


USER QUESTION:

{question}


TASK:

Convert the user's question into one valid
SQLite SQL query.

Use only the database tables and columns
provided above.

Return only the SQL query.
"""

    # Connect to Gemini
    client = get_gemini_client()

    try:

        # Send the question and schema to Gemini
        response = client.interactions.create(

            model=MODEL_NAME,

            system_instruction=SYSTEM_INSTRUCTION,

            input=prompt,

            generation_config={
                "temperature": 0.1,
                "max_output_tokens": 800
            }
        )

        # Get Gemini's response
        generated_text = response.output_text

        # Clean and return SQL
        sql_query = clean_sql_response(
            generated_text
        )

        return sql_query

    except AIEngineError:
        raise

    except Exception as error:

        raise AIEngineError(
            "Gemini API request failed. "
            "Check your internet connection, "
            "API key, model availability and usage limits. "
            f"Details: {error}"
        ) from error


# --------------------------------------------------
# STEP 7: CORRECT FAILED SQL USING GEMINI
# --------------------------------------------------

def correct_sql(question, failed_sql, error_message):
    """
    Ask Gemini to correct a failed SQL query.

    Inputs:
    1. Original user question
    2. Failed SQL query
    3. SQLite error message

    Output:
    Corrected SQL query
    """

    # Read the database structure again
    schema = get_schema_text()

    # Create a correction prompt
    prompt = f"""
DATABASE SCHEMA:

{schema}


ORIGINAL USER QUESTION:

{question}


PREVIOUS FAILED SQL QUERY:

{failed_sql}


SQLITE ERROR MESSAGE:

{error_message}


YOUR TASK:

Correct the failed SQL query.

Important instructions:

1. Understand the original user question.

2. Identify the reason for the SQL error.

3. Use only the actual table and column names
   available in the database schema.

4. Generate one valid SQLite SELECT query.

5. Do not modify or delete database records.

6. Do not change the user's original requirement.

7. Return only the corrected SQL query.

8. If the question cannot be answered using
   the available database, return CANNOT_ANSWER.
"""

    client = get_gemini_client()

    try:

        # Send the failed query and error to Gemini
        response = client.interactions.create(

            model=MODEL_NAME,

            system_instruction=SYSTEM_INSTRUCTION,

            input=prompt,

            generation_config={
                "temperature": 0.1,
                "max_output_tokens": 800
            },

            store=False
        )

        # Read corrected SQL
        corrected_text = response.output_text

        # Clean and validate generated SQL format
        corrected_sql = clean_sql_response(
            corrected_text
        )

        return corrected_sql

    except AIEngineError:
        raise

    except Exception as error:

        raise AIEngineError(
            f"Gemini SQL correction failed: {error}"
        ) from error
    
    # --------------------------------------------------
# STEP 8: AUTOMATIC SQL EXECUTION AND RETRIES
# --------------------------------------------------

def execute_with_self_correction(
    question,
    initial_sql,
    max_retries=None,
    max_rows=None
):
    """
    Execute SQL and automatically correct it
    when SQLite reports an execution error.

    MAX_RETRIES=2 means:
    1 initial execution
    + up to 2 correction attempts.
    """

    # Read retry configuration
    if max_retries is None:
        max_retries = int(
            os.getenv("MAX_RETRIES", "2")
        )

    # Read maximum result rows
    if max_rows is None:
        max_rows = int(
            os.getenv("MAX_ROWS", "100")
        )

    if max_retries < 0 or max_retries > 5:
        raise ValueError(
            "MAX_RETRIES must be between 0 and 5."
        )

    if max_rows < 1:
        raise ValueError(
            "MAX_ROWS must be greater than zero."
        )

    # Store the SQL currently being executed
    current_sql = clean_sql_response(initial_sql)

    # Store failed attempts
    attempt_history = []

    # Initial attempt + correction attempts
    for attempt_number in range(max_retries + 1):

        try:

            # Execute SQL using SQLite
            result = execute_readonly_query(
                current_sql,
                max_rows=max_rows
            )

            # Return successful result
            return {

                "question": question,

                "sql": current_sql,

                "result": result,

                "corrected": attempt_number > 0,

                "retries_used": attempt_number,

                "attempt_history": attempt_history

            }

        except SQLSafetyError:
            # Never ask AI to bypass a security restriction
            raise

        except SQLExecutionError as error:

            # Record the failed SQL and its error
            attempt_history.append({

                "attempt": attempt_number + 1,

                "sql": current_sql,

                "error": str(error)

            })

            # Stop after the final allowed attempt
            if attempt_number >= max_retries:

                raise AIEngineError(
                    "SQL execution failed after "
                    f"{max_retries} correction attempts. "
                    f"Last error: {error}"
                ) from error

            # Ask Gemini to correct the SQL
            current_sql = correct_sql(

                question=question,

                failed_sql=current_sql,

                error_message=str(error)

            )

    raise AIEngineError(
        "Unable to execute the SQL query."
    )

# --------------------------------------------------
# STEP 9: COMPLETE TEXT-TO-SQL PIPELINE
# --------------------------------------------------

def generate_and_execute(question):
    """
    Complete application workflow:

    1. Receive natural language question.
    2. Generate SQL using Gemini.
    3. Execute SQL using SQLite.
    4. Automatically correct execution errors.
    5. Return final SQL and database results.
    """ 

    # Generate initial SQL
    generated_sql = generate_sql(question)

    # Execute and apply self-correction
    final_result = execute_with_self_correction(
        question=question,
        initial_sql=generated_sql
    )

    return final_result