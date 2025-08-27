from fastapi import FastAPI, File, UploadFile, Form, HTTPException
import os
import uuid

from crewai import Crew, Process
from agents import doctor, nutritionist, exercise_specialist, verifier
from task import help_patients, nutrition_analysis, exercise_planning, verification

from celery import Celery
from sqlalchemy import create_engine, Column, String, Integer, Text
from sqlalchemy.orm import declarative_base, sessionmaker

app = FastAPI(title="Blood Test Report Analyser")

# Celery configuration
celery_app = Celery(
    "worker",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0"
)

# Database setup (SQLite for demo)
DATABASE_URL = "sqlite:///./results.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
Base = declarative_base()


class AnalysisResult(Base):
    __tablename__ = "analysis_results"
    id = Column(Integer, primary_key=True, index=True)
    file_name = Column(String, index=True)
    query = Column(String)
    analysis = Column(Text)


Base.metadata.create_all(bind=engine)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def run_crew(query: str, file_path: str = "data/sample.pdf"):
    """Run the AI crew for analysis."""
    try:
        medical_crew = Crew(
            agents=[doctor, nutritionist, exercise_specialist, verifier],
            tasks=[help_patients, nutrition_analysis, exercise_planning, verification],
            process=Process.sequential,
        )
        result = medical_crew.kickoff({'query': query, 'file_path': file_path})

        # Always return safe string
        if not result:
            return "No analysis result generated"

        return str(result)

    except Exception as e:
        return f"Error during analysis: {str(e)}"


@celery_app.task(bind=True)
def analyze_task(self, query, file_path, file_name):
    """Celery task to analyze blood report."""
    try:
        response = run_crew(query=query.strip(), file_path=file_path)

        db = SessionLocal()
        db_result = AnalysisResult(
            file_name=file_name,
            query=query,
            analysis=str(response)
        )
        db.add(db_result)
        db.commit()
        db.close()

        return {"status": "completed", "analysis": str(response)}

    except Exception as e:
        return {"status": "error", "detail": str(e)}


@app.get("/")
async def root():
    return {"message": "Blood Test Report Analyser API is running"}


@app.post("/analyze")
async def analyze_blood_report(
    file: UploadFile = File(...),
    query: str = Form(default="Summarise my Blood Test Report")
):
    file_id = str(uuid.uuid4())
    file_path = f"outputs/blood_test_report_{file_id}.pdf"
    try:
        os.makedirs("data", exist_ok=True)
        with open(file_path, "wb") as f:
            content = await file.read()
            f.write(content)

        if not query:
            query = "Summarise my Blood Test Report"

        # Queue the analysis task
        task = analyze_task.delay(query, file_path, file.filename)
        return {
            "status": "queued",
            "query": query,
            "task_id": task.id,
            "file_processed": file.filename
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing blood report: {str(e)}")


@app.get("/result/{task_id}")
async def get_result(task_id: str):
    """Fetch the result of a Celery task."""
    result = celery_app.AsyncResult(task_id)

    if result.state == "PENDING":
        return {"status": "pending"}
    elif result.state == "SUCCESS":
        res = result.result
        return {
            "status": "success",
            "result": res if isinstance(res, dict) else str(res)
        }
    elif result.state == "FAILURE":
        return {"status": "error", "detail": str(result.info)}
    else:
        return {"status": result.state}


@app.get("/history")
async def get_history():
    """Fetch all past analysis results from DB."""
    db = SessionLocal()
    results = db.query(AnalysisResult).all()
    db.close()
    return [
        {
            "id": r.id,
            "file_name": r.file_name,
            "query": r.query,
            "analysis": r.analysis
        } for r in results
    ]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)  # Run: uvicorn main:app --reload
