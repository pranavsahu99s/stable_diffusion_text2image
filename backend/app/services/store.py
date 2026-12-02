import torch
import os
from diffusers import StableDiffusionPipeline, DPMSolverMultistepScheduler
from fastapi import HTTPException
from typing import Optional

# --- Global App State ---
app_state = {
    "pipe": None,
    "current_model": None,
    "current_lora": None
}

# --- Determine base directory ---
# In the new structure, backend/app/services/store.py is 3 levels deep from root if we consider backend/ as root of python context?
# Use environment variable or relative path carefully.
# Let's assume the app is run from the project root for now, or we standardize on paths.
# The original app.py used __file__ to find models.
# If we run `python -m backend.app.main` from project root:
# BASE_DIR would be .../backend/app/services
# We want .../models (which is currently at project root)

# Let's fix the paths.
# Original: /home/pranav/ddrive/projects/stable_diffusion_extended_project/models
# New file: /home/pranav/ddrive/projects/stable_diffusion_extended_project/backend/app/services/store.py
# So we need to go up 3 levels to get to project root.

current_file_dir = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(current_file_dir, "../../../"))
print(f"[Store] PROJECT_ROOT resolved to: {PROJECT_ROOT}")
MODELS_DIR = os.path.join(PROJECT_ROOT, "models")
CHECKPOINTS_DIR = os.path.join(MODELS_DIR, "checkpoints")
LORAS_DIR = os.path.join(MODELS_DIR, "loras")
OUTPUTS_DIR = os.path.join(PROJECT_ROOT, "outputs")


DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# check for peft
try:
    import peft
    PEFT_AVAILABLE = True
except ImportError:
    PEFT_AVAILABLE = False

ENABLE_NSFW_FILTER = os.getenv("ENABLE_NSFW_FILTER", "false").lower() == "true"

def load_local_model(model_name: str, lora_name: Optional[str] = None):
    """
    Loads a local checkpoint model into the pipeline.
    """
    
    # Check if we can use the cached pipeline
    can_reuse_cache = (
        app_state["current_model"] == model_name and
        app_state["current_lora"] == lora_name and
        app_state["pipe"] is not None
    )
    
    if can_reuse_cache:
        print(f"[Local] Reusing cached pipeline: {model_name} with LoRA: {lora_name}")
        return app_state["pipe"]
    
    # Otherwise, we need to reload everything from scratch
    print(f"[Local] State changed - reloading pipeline from scratch...")
    print(f"  Previous: model={app_state['current_model']}, lora={app_state['current_lora']}")
    print(f"  Requested: model={model_name}, lora={lora_name}")
    
    # Clear everything from memory first
    if app_state["pipe"] is not None:
        print("[Local] Clearing old pipeline from VRAM...")
        try:
            app_state["pipe"].to("cpu")
        except:
            pass
        del app_state["pipe"]
        app_state["pipe"] = None
        app_state["current_model"] = None
        app_state["current_lora"] = None
        torch.cuda.empty_cache()

    # Load the base model fresh
    print(f"[Local] Loading fresh pipeline: {model_name}...")
    model_path = os.path.join(CHECKPOINTS_DIR, model_name)
    
    if not os.path.exists(model_path):
        raise HTTPException(status_code=404, detail=f"Model file not found: {model_name}")

    try:
        print("[Local] Loading checkpoint with enhanced compatibility settings...")
        
        # Load with minimal assumptions about the model
        pipe = StableDiffusionPipeline.from_single_file(
            model_path,
            torch_dtype=torch.float16,
            load_safety_checker=True,
        )
        
        # Apply the NSFW filter setting
        if not ENABLE_NSFW_FILTER:
            if hasattr(pipe, "safety_checker"):
                pipe.safety_checker = None
            print("[Local] NSFW filter has been manually disabled.")
        else:
            print("[Local] NSFW filter is ENABLED.")

        # Move to device after loading
        pipe = pipe.to(DEVICE)
        
        # Set up the scheduler
        pipe.scheduler = DPMSolverMultistepScheduler.from_config(pipe.scheduler.config)
        
        # Update state
        app_state["pipe"] = pipe
        app_state["current_model"] = model_name
        app_state["current_lora"] = None
        print(f"[Local] Base pipeline loaded successfully: {model_name}")

    except Exception as e:
        print(f"[Local] Error loading model: {e}")
        app_state["pipe"] = None
        app_state["current_model"] = None
        app_state["current_lora"] = None
        torch.cuda.empty_cache()
        raise HTTPException(status_code=500, detail=f"Error loading checkpoint: {str(e)}")    

    return app_state["pipe"]
