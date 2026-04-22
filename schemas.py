from pydantic import BaseModel

class UserCreate(BaseModel):
    username: str
    password: str

class TaskCreate(BaseModel):
    title: str
    
class TaskOut(BaseModel):
    id: int
    title: str

    class Config:
        from_attributes = True