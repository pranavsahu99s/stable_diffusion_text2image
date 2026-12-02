from fastapi import APIRouter, HTTPException
import os
from backend.app.services.store import CHECKPOINTS_DIR, LORAS_DIR
from backend.app.services.model_scanner import ModelScanner

router = APIRouter()

def get_model_list_detailed(path: str):
    """Returns a list of detailed model objects."""
    if not os.path.exists(path):
        return []
    
    models = []
    for f in os.listdir(path):
        if f.endswith((".safetensors", ".ckpt")):
            full_path = os.path.join(path, f)
            info = ModelScanner.scan_file(full_path)
            if info:
                models.append(info)
    return models

@router.get("/get-local-models")
async def get_local_models():
    """Endpoint to list available local models with details."""
    try:
        checkpoints = get_model_list_detailed(CHECKPOINTS_DIR)
        loras = get_model_list_detailed(LORAS_DIR)
        return {
            "checkpoints": checkpoints,
            "loras": loras
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
