"""
Phase 4 Testing

Tests:
1. Normal SQL generation and execution.
2. Automatic SQL self-correction.
3. Database write protection.
"""

from ai_engine import (
    generate_and_execute,
    execute_with_self_correction
)

from sql_safety import (
    execute_readonly_query,
    SQLSafetyError
)


# --------------------------------------------------
# TEST 1: NORMAL SQL EXECUTION
# --------------------------------------------------

def test_normal_execution():

    print("\nTEST 1: NORMAL SQL EXECUTION")

    question = "Show all customers from Chennai"

    result = generate_and_execute(question)

    print("\nGenerated SQL:")
    print(result["sql"])

    print("\nDatabase Results:")

    for row in result["result"]["rows"]:
        print(row)

    print("\nNumber of records:",
          result["result"]["row_count"])

    print("Execution successful!")


# --------------------------------------------------
# TEST 2: AUTOMATIC SQL CORRECTION
# --------------------------------------------------

def test_self_correction():

    print("\nTEST 2: AUTOMATIC SQL CORRECTION")

    question = "Show each customer's name and city"

    # Deliberately use an incorrect column name
    wrong_sql = """
    SELECT customer_name, location
    FROM customers;
    """

    print("\nInitial Incorrect SQL:")
    print(wrong_sql)

    # Execute and allow Gemini to correct it
    result = execute_with_self_correction(

        question=question,

        initial_sql=wrong_sql,

        max_retries=2

    )

    print("\nCorrected SQL:")
    print(result["sql"])

    print("\nCorrected Database Results:")

    for row in result["result"]["rows"]:
        print(row)

    print("\nCorrection successful:",
          result["corrected"])

    print("Retries used:",
          result["retries_used"])


# --------------------------------------------------
# TEST 3: DATABASE WRITE PROTECTION
# --------------------------------------------------

def test_database_protection():

    print("\nTEST 3: DATABASE WRITE PROTECTION")

    unsafe_sql = "DELETE FROM customers"

    try:

        execute_readonly_query(unsafe_sql)

        print("ERROR: Unsafe query was not blocked.")

    except SQLSafetyError as error:

        print("Unsafe query successfully blocked!")

        print("Reason:", error)


# --------------------------------------------------
# RUN ALL TESTS
# --------------------------------------------------

if __name__ == "__main__":

    try:

        test_normal_execution()

        test_self_correction()

        test_database_protection()

        print("\nALL PHASE 4 TESTS COMPLETED.")

    except Exception as error:

        print("\nTEST FAILED.")

        print("Error:", error)