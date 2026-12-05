"""Flask web application for the Text-to-SQL AI Assistant.

This app expects Phase 3/4 functions:
    ai_engine.generate_and_execute(question)
    database.initialize_database()
    sql_safety.SQLSafetyError
"""

from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request

from ai_engine import AIEngineError, generate_and_execute
from database import initialize_database
from sql_safety import SQLSafetyError, SQLExecutionError


BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024  # Limit incoming JSON size.

# Create the sample database if it does not already exist.
initialize_database()


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/health")
def health():
    """Simple status endpoint used by the UI connection indicator."""
    return jsonify({"status": "ok", "database": "ready"})


@app.post("/api/query")
def query_database():
    """Generate SQL with Gemini, execute it, and return rows to the UI."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"success": False, "error": "Please send a valid JSON request."}), 400

    question = payload.get("question", "")
    if not isinstance(question, str):
        return jsonify({"success": False, "error": "Your question must be text."}), 400

    question = question.strip()
    if not question:
        return jsonify({"success": False, "error": "Please enter a question first."}), 400
    if len(question) > 1000:
        return jsonify({"success": False, "error": "Please keep your question under 1,000 characters."}), 400

    try:
        result = generate_and_execute(question)
        query_result = result.get("result", {})
        corrections = int(result.get("retries_used", 0))

        return jsonify({
            "success": True,
            "question": result.get("question", question),
            "sql": result.get("sql", ""),
            "columns": query_result.get("columns", []),
            "rows": query_result.get("rows", []),
            "row_count": query_result.get("row_count", 0),
            "truncated": query_result.get("truncated", False),
            "corrected": bool(result.get("corrected", False)),
            "corrections": corrections,
            "attempt_history": result.get("attempt_history", []),
            "message": (
                f"Query executed successfully after {corrections} self-correction attempt(s)."
                if corrections
                else "Query generated and executed successfully."
            ),
        })

    except SQLSafetyError as exc:
        return jsonify({
            "success": False,
            "error": "This query was blocked by the read-only safety checks.",
            "details": str(exc),
        }), 403

    except SQLExecutionError as exc:
        return jsonify({
            "success": False,
            "error": "The SQL query could not be executed.",
            "details": str(exc),
        }), 422

    except AIEngineError as exc:
        # AIEngineError covers missing API configuration, model/API failures,
        # and queries that still fail after the permitted correction attempts.
        app.logger.warning("Text-to-SQL request could not be completed: %s", exc)
        return jsonify({
            "success": False,
            "error": str(exc),
        }), 502

    except (TypeError, ValueError) as exc:
        return jsonify({"success": False, "error": str(exc)}), 400

    except Exception:
        app.logger.exception("Unexpected error while processing a Text-to-SQL request")
        return jsonify({
            "success": False,
            "error": "An unexpected server error occurred. Check the VS Code terminal for details.",
        }), 500


if __name__ == "__main__":
    # Local development only. Do not expose Flask's debug server publicly.
    app.run(host="127.0.0.1", port=5000, debug=True)
