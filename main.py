from fastapi import FastAPI
from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal
from database import engine, Base
import models, schemas, auth
from auth import get_current_user, require_admin


app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

Base.metadata.create_all(bind=engine)

@app.get("/")
def root():
    return {"message": "API is working"}

@app.post("/register")
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    hashed = auth.hash_password(user.password)
    # new_user = models.User(username=user.username, password=hashed)
    new_user = models.User(username=user.username, password=hashed, role="admin")
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User created"}

@app.post("/login")
def login(user: schemas.UserCreate, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.username == user.username).first()
    
    if not db_user or not auth.verify_password(user.password, db_user.password):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    token = auth.create_token({"sub": db_user.username, "role": db_user.role})
    return {"access_token": token}

@app.get("/protected")
def protected(user = Depends(get_current_user)):
    return {"message": "You are authorized", "user": user}

@app.post("/tasks")
def create_task(
    task: schemas.TaskCreate,
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    db_user = db.query(models.User).filter(models.User.username == user["sub"]).first()
    new_task = models.Task(
        title=task.title,
        owner_id=db_user.id
    )
    db.add(new_task)
    db.commit()
    db.refresh(new_task)
    return new_task

@app.get("/tasks")
def get_tasks(
    db: Session = Depends(get_db),
    user = Depends(get_current_user)
):
    db_user = db.query(models.User).filter(models.User.username == user["sub"]).first()
    # return db.query(models.Task).all()
    return db.query(models.Task).filter(models.Task.owner_id == db_user.id).all()

@app.delete("/tasks/{task_id}")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    user = Depends(require_admin)
):
    task = db.query(models.Task).filter(models.Task.id == task_id).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    db.delete(task)
    db.commit()
    return {"message": "Task deleted"}