from pydantic import BaseModel

class Task(BaseModel):
    user_id : int
    title : str
    is_completed : bool 


class TaskUpdate(BaseModel):
    title: str | None = None
    is_completed: bool | None = None  


class TaskResponse(BaseModel):
    user_id : int
    task_id : int
    title : str
    is_completed : bool 
    
        