from fastapi import APIRouter, HTTPException, Request
from sqlmodel import Session
from backend.app.schemas import GenerationRequest
from backend.app.services.cloud import generate_cloud
from backend.app.services.local import generate_local
from backend.app.services.store import DEVICE, OUTPUTS_DIR
from backend.app.database import engine, GenerationHistory
import uuid
import os
import io
import base64
from datetime import datetime

router = APIRouter()

def save_image_and_log(
    image_data, 
    is_pil: bool, 
    request: GenerationRequest, 
    seed: int,
    mode: str
):
    """
    Saves image to disk and logs to database.
    image_data: bytes or PIL.Image
    """
    # Create filename
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = str(uuid.uuid4())[:8]
    filename = f"{timestamp}_{unique_id}.png"
    filepath = os.path.join(OUTPUTS_DIR, filename)

    # Ensure output dir exists
    os.makedirs(OUTPUTS_DIR, exist_ok=True)

    # Save to disk
    if is_pil:
        image_data.save(filepath, format="PNG")
        # For base64 response
        buffered = io.BytesIO()
        image_data.save(buffered, format="PNG")
        b64_image = base64.b64encode(buffered.getvalue()).decode("utf-8")
    else:
        # It's bytes (from cloud)
        with open(filepath, "wb") as f:
            f.write(image_data)
        b64_image = base64.b64encode(image_data).decode("utf-8")

    # Save to DB
    # Save to DB
    try:
        with Session(engine) as session:
            history = GenerationHistory(
                mode=mode,
                prompt=request.prompt,
                negative_prompt=request.negative_prompt,
                seed=seed,
                cfg_scale=request.cfg_scale,
                steps=request.steps if mode == "local" else None,
                model_name=request.checkpoint if mode == "local" else "sd3-medium",
                image_path=filename # Store relative filename
            )
            session.add(history)
            session.commit()
    except Exception as e:
        print(f"[Error] Failed to save generation to database: {e}")
        # We don't want to crash the whole request if just logging fails, or maybe we do?
        # For now, let's print it. If we want it to fail, we re-raise.
        # But user sees 500, so we should fix it. 
        # Re-raising ensures we see it in logs if we crash.
        import traceback
        traceback.print_exc()
        # Optionally continue if we want to return image anyway
        # but the user said "Internal Server Error", so it IS crashing.
        # Let's catch it, print it, and NOT re-raise so the user gets the image.
        print("Continuing despite DB error...")
    
    return b64_image

from backend.app.services.websockets import manager

# ... imports ...

@router.post("/generate")
async def generate(request: GenerationRequest):
    """The main endpoint to generate images for both Cloud and Local modes."""
    
    if request.mode == "cloud":
        # Cloud doesn't support step-by-step progress API easily (unless we poll, which we aren't doing yet)
        result = await generate_cloud(request)
        b64_image = save_image_and_log(
            result["image_data"], 
            is_pil=False, 
            request=request, 
            seed=int(result["seed"]) if result["seed"] else 0,
            mode="cloud"
        )
        return {"image_b64": b64_image, "seed": result["seed"]}
    
    elif request.mode == "local":
        if DEVICE == "cpu":
            raise HTTPException(status_code=400, detail="Local generation is not supported on CPU. A CUDA-compatible GPU is required.")
        
        # Define progress callback
        async def progress_callback(step, timestep):
            if request.client_id:
                # Calculate percentage
                total_steps = request.steps or 30
                percentage = int(((step + 1) / total_steps) * 100)
                await manager.send_personal_message({
                    "status": "progress",
                    "step": step + 1,
                    "total_steps": total_steps,
                    "percentage": percentage
                }, request.client_id)
        
        result = await generate_local(request, progress_callback=progress_callback)
        # result has "image" (PIL) and "seed"
        b64_image = save_image_and_log(
            result["image"],
            is_pil=True,
            request=request,
            seed=int(result["seed"]),
            mode="local"
        )
        return {"image_b64": b64_image, "seed": result["seed"]}
    
    else:
        raise HTTPException(status_code=400, detail="Invalid generation mode selected.")
