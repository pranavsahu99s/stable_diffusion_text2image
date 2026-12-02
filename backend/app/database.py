from typing import Optional
from sqlmodel import Field, SQLModel, create_engine, Session
import os
from datetime import datetime

# Define the database file path
# We'll put it in the backend directory for now
# using relative path logic similar to main.py
current_file_dir = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(current_file_dir, "../../"))
SQLITE_FILE_NAME = "database.db"
# Save DB in the project root to ensure directory exists
db_path = os.path.join(PROJECT_ROOT, SQLITE_FILE_NAME)
SQLITE_URL = f"sqlite:///{db_path}"

print(f"[Database] SQLite DB Path: {db_path}")

engine = create_engine(SQLITE_URL, echo=False)

class GenerationHistory(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    mode: str # "cloud" or "local"
    prompt: str
    negative_prompt: Optional[str] = None
    seed: int
    cfg_scale: float
    steps: Optional[int] = None
    model_name: Optional[str] = None # Checkpoint name or "sd3-medium"
    image_path: str # Relative path to the saved image

def create_db_and_tables():
    SQLModel.metadata.create_all(engine)

def get_session():
    with Session(engine) as session:
        yield session
