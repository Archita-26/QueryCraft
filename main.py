from fastapi import FastAPI, HTTPException

from database import engine
from models import Base

from sqlalchemy.orm import Session
from database import SessionLocal
from models import Question
from schemas import QuestionResponse, QuestionCreate
from typing import List

from fastapi import Depends

from passlib.context import CryptContext

from models import Submission
from schemas import SubmissionCreate

from sqlalchemy import text

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

Base.metadata.create_all(bind=engine)
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
app = FastAPI()

@app.get("/")
def read_root():
    return {"message": "Welcome to QueryCraft!"}

@app.get("/questions", response_model=List[QuestionResponse])
def get_questions(db: Session = Depends(get_db)):
    questions = db.query(Question).all()
    return questions

@app.post("/questions", response_model=QuestionResponse)
def create_question(question: QuestionCreate, db: Session = Depends(get_db)):
    new_question = Question(**question.dict())
    db.add(new_question)
    db.commit()
    db.refresh(new_question)
    return new_question

from models import User
from schemas import UserCreate

@app.post("/signup")
def signup(user: UserCreate, db: Session = Depends(get_db)):
    # Email pehle se registered hai ya nahi (schemas.py email ko lowercase kar deta hai)
    existing_user = db.query(User).filter(User.email == user.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="This email is already registered")

    hashed_password = pwd_context.hash(user.password)
    new_user = User(name=user.name, email=user.email, password=hashed_password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User created successfully", "user_id": new_user.id}

@app.post("/login")
def login(email: str, password: str, db: Session = Depends(get_db)):
    # Signup mein email lowercase save hota hai, isliye yahan bhi lowercase karna zaroori hai
    email = email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not pwd_context.verify(password, user.password):
        return {"error": "Invalid email or password"}
    return {"message": "Login successful", "user_id": user.id, "name": user.name}
    

@app.post("/submissions")
def create_submission(submission: SubmissionCreate, db: Session = Depends(get_db)):
    question = db.query(Question).filter(Question.id == submission.question_id).first()
    if not question:
        return {"error": "Question not found"}

    is_correct = 0
    try:
        user_result = db.execute(text(submission.submitted_query)).fetchall()
        correct_result = db.execute(text(question.expected_query)).fetchall()
        if set(map(tuple, user_result)) == set(map(tuple, correct_result)):
            is_correct = 1
    except Exception as e:
        return {"error": str(e)}

    new_submission = Submission(
        user_id=submission.user_id,
        question_id=submission.question_id,
        submitted_query=submission.submitted_query,
        is_correct=is_correct
    )
    db.add(new_submission)
    db.commit()
    db.refresh(new_submission)
    return {"message": "Submission checked", "is_correct": bool(is_correct)}

@app.post("/run-query")
def run_query(query: str, db: Session = Depends(get_db)):
    if not query.strip().lower().startswith("select"):
        return {"error": "Only SELECT queries are allowed"}
    try:
        result = db.execute(text(query))
        rows = [dict(row._mapping) for row in result]
        return {"result": rows}
    except Exception as e:
        return {"error": str(e)}