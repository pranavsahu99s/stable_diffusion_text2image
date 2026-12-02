from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
import os
import uvicorn
from dotenv import load_dotenv

# Load .env before the services read STABILITY_API_KEY / ENABLE_NSFW_FILTER at import time
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../.env"))

from backend.app.services.store import CHECKPOINTS_DIR, LORAS_DIR, app_state
from backend.app.routers import generation, models, websockets
from backend.app.database import create_db_and_tables
import torch

# Define lifespan explicitly here (or import if complex)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- Create model directories if they don't exist ---
    create_db_and_tables()
    os.makedirs(CHECKPOINTS_DIR, exist_ok=True)
    os.makedirs(LORAS_DIR, exist_ok=True)
    
    yield
    
    # --- Clean up ---
    print("[Server] Shutting down... cleaning up state.")
    app_state.clear()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

app = FastAPI(lifespan=lifespan)

# Include routers
app.include_router(generation.router, prefix="/api")
app.include_router(models.router, prefix="/api")
app.include_router(websockets.router) # WS is usually at root or /ws

# Determine paths
# We are currently avoiding __file__ logic for BASE_DIR if possible, or using it carefully.
# If this file is backend/app/main.py
current_file_dir = os.path.dirname(os.path.abspath(__file__))
# Project root is 3 levels up: backend/app/main.py -> backend/app -> backend -> root
PROJECT_ROOT = os.path.abspath(os.path.join(current_file_dir, "../../"))

# Serve static files for the "Legacy" frontend (index.html) until we replace it.
# We can mount the root to serve static files, but API takes precedence.
# Actually, the original app served index.html at /.

# Serve the built React app (frontend/dist) from the same port when it exists,
# so production needs a single process. Falls back to the legacy single-page UI.
REACT_DIST = os.path.join(PROJECT_ROOT, "frontend", "dist")
if os.path.isdir(os.path.join(REACT_DIST, "assets")):
    app.mount("/assets", StaticFiles(directory=os.path.join(REACT_DIST, "assets")), name="assets")

@app.get("/", response_class=FileResponse)
async def get_index():
    react_index = os.path.join(REACT_DIST, "index.html")
    if os.path.exists(react_index):
        return FileResponse(react_index)
    return FileResponse(os.path.join(PROJECT_ROOT, "index.html"))

@app.get("/style.css", response_class=FileResponse)
async def get_css():
    css_file_path = os.path.join(PROJECT_ROOT, "style.css")
    return FileResponse(css_file_path)

# If we want to run this file directly
if __name__ == "__main__":
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=7860, reload=True)
