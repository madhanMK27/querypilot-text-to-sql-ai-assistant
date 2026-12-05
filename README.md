# QueryPilot – Text-to-SQL AI Assistant with Self-Correction

An AI-powered application that converts natural language questions into SQL queries, executes them against an SQLite database, and automatically attempts to correct SQL execution errors.

## Project Overview

## Application Screenshots

### Dashboard

![QueryPilot Dashboard](screenshots/dashboard.png)

### Generated SQL Query

![Generated SQL](screenshots/generated_sql.png)

### Database Query Results

![Query Results](screenshots/query_results.png)

QueryPilot allows users to interact with a database using simple English questions without manually writing SQL queries.

The application uses a Large Language Model (LLM) through the Gemini API to understand user questions, generate SQL queries, and retrieve relevant database information.

It also includes an automatic SQL self-correction mechanism that uses database execution errors to request corrected queries.

## Key Features

- Natural Language to SQL Query Generation
- Gemini API Integration
- SQLite Database Connectivity
- Automatic SQL Error Detection
- AI-Powered SQL Self-Correction
- Automatic Query Retry Mechanism
- Read-Only SQL Execution
- Interactive Web Dashboard
- Dynamic Database Results Table
- Database Schema Integration

## Technologies Used

| Technology | Purpose                                           |
| ---------- | ------------------------------------------------- |
| Python     | Application development                           |
| Flask      | Backend web framework                             |
| Gemini API | Natural language understanding and SQL generation |
| SQLite     | Relational database                               |
| HTML       | Webpage structure                                 |
| CSS        | Frontend styling                                  |
| JavaScript | Frontend interactions                             |

## Database Structure

The application uses an online shopping sample database with four related tables:

| Table       | Records |
| ----------- | ------: |
| Customers   |      40 |
| Products    |      40 |
| Orders      |      40 |
| Order Items |      74 |
| **Total**   | **194** |

The sample database is generated locally using the Python database and sample-data scripts.

## Project Architecture

1. User enters a natural language question.
2. Flask receives the question.
3. The AI engine retrieves the SQLite database schema.
4. Gemini generates an SQL query.
5. The SQL safety module validates and executes the query.
6. If SQL execution fails, the error is sent back to Gemini for correction.
7. The corrected query is executed again.
8. The final SQL query and database results are displayed on the dashboard.

## Project Structure

```text
querypilot-text-to-sql-ai-assistant/
│
├── app.py
├── ai_engine.py
├── database.py
├── sql_safety.py
├── add_sample_data.py
├── requirements.txt
├── .env.example
├── .gitignore
│
├── data/
│   └── Generated locally
│
├── templates/
│   └── index.html
│
├── static/
│   ├── style.css
│   └── script.js
│
└── screenshots/
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/madhanMK27/querypilot-text-to-sql-ai-assistant.git
```

### 2. Open the project folder

```bash
cd querypilot-text-to-sql-ai-assistant
```

### 3. Create a virtual environment

```bash
python -m venv .venv
```

### 4. Activate the virtual environment

For Windows Git Bash:

```bash
source .venv/Scripts/activate
```

### 5. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 6. Configure the Gemini API key

Create a `.env` file in the project root using `.env.example` as a reference.

Add your own API key:

```env
GEMINI_API_KEY=your_actual_api_key
GEMINI_MODEL=gemini-3.1-flash-lite
MAX_RETRIES=2
MAX_ROWS=100
```

Get an API key from:

https://aistudio.google.com/apikey

Never upload your actual `.env` file or API key to GitHub.

### 7. Create the database

```bash
python database.py
```

### 8. Insert additional sample records

```bash
python add_sample_data.py
```

### 9. Run the application

```bash
python app.py
```

### 10. Open the application

Visit:

http://127.0.0.1:5000

## Example Questions

Try asking:

- Show all customers from Chennai.
- How many customers are in the database?
- Show the top 5 products by revenue.
- Calculate total revenue from delivered orders.
- Count orders by status.
- Show the top 10 customers by total spending.

## SQL Self-Correction

When an SQL query fails during execution, the application captures the SQLite error and sends the failed query and error message back to the AI.

The AI attempts to generate corrected SQL using the available database schema.

The application then executes the corrected query, subject to the configured retry limit.

## Database Security

- Only read-only queries are permitted.
- Generated SQL is validated before execution.
- SQLite authorizer restrictions prevent database modifications.
- INSERT, UPDATE, DELETE and DROP operations are blocked.

## Future Enhancements

- Support for additional database systems.
- Query history and saved queries.
- Advanced data visualization.
- Exporting query results to CSV and Excel.
- Improved SQL validation and query accuracy.

## Author

**Madhan Kumar R**

Project: Text-to-SQL AI Assistant with Self-Correction

GitHub: https://github.com/madhanMK27

---

_Developed as an academic and practical AI application project._
