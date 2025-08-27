# Blood Test Analyser Debugged

## Overview

This project is a FastAPI-based AI-powered blood test report analyzer. It uses CrewAI agents to generate creative, sometimes humorous, and informative analyses of uploaded blood test PDFs. The system is production-ready with Celery for background task processing and a database for storing results.

---

## Bugs Found & How We Fixed Them

### 1. **Import Errors**
- **Problem:** Missing or incorrect imports for `PDFLoader`, `OpenAI`, and `Agent`.
- **Fix:** Corrected imports to:
  - `from langchain.document_loaders import PDFLoader`
  - `from crewai.llms.openai import OpenAI`
  - `from crewai import Agent`

### 2. **Pydantic and Opentelemetry Version Conflicts**
- **Problem:** `crewai==0.130.0` requires `pydantic>=2.4.2` and `opentelemetry-api>=1.30.0`, but older versions were pinned.
- **Fix:** Updated `requirements.txt` to use compatible versions:
  - `pydantic>=2.4.2`
  - `opentelemetry-api>=1.30.0` (and related packages)

### 3. **Tool Signature and Usage**
- **Problem:** CrewAI tools had inconsistent signatures and were not always passed context correctly.
- **Fix:** Standardized all tool signatures to accept a `context` dictionary and updated all agent/task references.

### 4. **LLM Initialization**
- **Problem:** LLM was not initialized properly.
- **Fix:** Used `OpenAI` from `crewai.llms.openai` and loaded the API key from `.env`.

### 5. **Celery Not Recognized**
- **Problem:** `celery` command not found on Windows.
- **Fix:** Added instructions to use `python -m celery ...` and ensured Celery is installed in the active environment.

### 6. **Celery App Import Error**
- **Problem:** Celery could not import the app due to import errors in `agents.py`.
- **Fix:** Fixed all import paths and ensured all dependencies are installed.

### 7. **File Path Handling**
- **Problem:** Uploaded file path was not passed through the context, so only the default sample was analyzed.
- **Fix:** Passed the uploaded file path through the context to all tools and agents.

---

## Bonus Features

- **Queue Worker Model:** Uses Celery + Redis for concurrent, background analysis.
- **Database Integration:** Stores all analysis results in SQLite. `/history` endpoint lists all past analyses.

---

## Setup Instructions

1. **Install requirements:**
   ```sh
   pip install -r requirements.txt
   ```

2. **Start Redis server** (required for Celery):
   - On Windows: Download from [https://redis.io/download](https://redis.io/download) and run `redis-server`.
   - On Linux/macOS: `redis-server`

3. **Start Celery worker:**
   ```sh
   python -m celery -A main.celery_app worker --loglevel=info
   ```

4. **Run the FastAPI server:**
   ```sh
   uvicorn main:app --reload
   ```

5. **Set your OpenAI API key in `.env`:**
   ```
   OPENAI_API_KEY=sk-...
   ```

---

## API Endpoints

### `POST /analyze`
Upload a blood test PDF and a query for analysis.

**Example:**
```sh
curl -F "file=@data/sample.pdf" -F "query=Summarise my Blood Test Report" http://localhost:8000/analyze
```
**Sample Output:**
```json
{
  "status": "queued",
  "query": "Summarise my Blood Test Report",
  "task_id": "e2a1b6c7-1234-4f56-8abc-9d1234567890",
  "file_processed": "sample.pdf"
}
```

---

### `GET /result/{task_id}`
Check the status or result of your analysis.

**Example:**
```sh
curl http://localhost:8000/result/e2a1b6c7-1234-4f56-8abc-9d1234567890
```
**Possible Outputs:**
- **Pending:**
    ```json
    {
      "status": "pending"
    }
    ```
- **Success:**
    ```json
    {
      "status": "success",
      "analysis": "Here is your (possibly humorous or made-up) blood test analysis and recommendations..."
    }
    ```
- **Error:**
    ```json
    {
      "status": "error",
      "detail": "Error message here"
    }
    ```

---

### `GET /history`
List all past analyses.

**Example:**
```sh
curl http://localhost:8000/history
```
**Sample Output:**
```json
[
  {
    "id": 1,
    "file_name": "sample.pdf",
    "query": "Summarise my Blood Test Report",
    "analysis": "Here is your (possibly humorous or made-up) blood test analysis and recommendations..."
  },
  {
    "id": 2,
    "file_name": "blood_test_report_abc.pdf",
    "query": "What should I eat?",
    "analysis": "Nutrition advice and more..."
  }
]
```

---

## Workflow Explanation

1. **User uploads a PDF and query** via `/analyze`.
2. **API saves the file** and **queues a Celery task** for analysis.
3. **Celery worker picks up the task**, runs the CrewAI agents on the uploaded file, and stores the result in the database.
4. **User polls `/result/{task_id}`** to check if the analysis is ready.
5. **Once complete,** the result is returned and also available in `/history`.

---

## Notes

- The analysis is intentionally creative and may include made-up advice, as per the agent/task design.
- For production, use a robust database (e.g., PostgreSQL) and secure your API.
- You can interact with the API using Swagger UI at [http://localhost:8000/docs](http://localhost:8000/docs).

---