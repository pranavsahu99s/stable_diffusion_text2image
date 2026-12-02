import torch
import os
import io
import base64
import asyncio
from fastapi import HTTPException
from functools import partial
from backend.app.services.store import load_local_model, app_state, PEFT_AVAILABLE, CHECKPOINTS_DIR, LORAS_DIR, DEVICE

def image_to_base64(image):
    """Converts a PIL image to a base64 string."""
    buffered = io.BytesIO()
    image.save(buffered, format="PNG")
    return base64.b64encode(buffered.getvalue()).decode("utf-8")

def generation_callback_wrapper(pipe, step_index, timestep, callback_kwargs, progress_callback=None, loop=None):
    """
    Wrapper to call the async progress callback from the sync diffusers callback.
    """
    if progress_callback and loop:
         # Calculate percentage? diffusers usually gives step_index
         # We can pass total_steps in the partial
         # But the callback signature is fixed in diffusers.
         # So we pass percentage in progress_callback(step_index)
         
         # Schedule the async callback on the main loop
         asyncio.run_coroutine_threadsafe(progress_callback(step_index, timestep), loop)
    
    return callback_kwargs

def run_pipeline(pipe, prompt, negative_prompt, steps, cfg_scale, generator, progress_callback=None, loop=None):
    """
    Runs the pipeline. This is a blocking function to be run in an executor.
    """
    callback_fn = None
    if progress_callback and loop:
        # Create a partial to fit the signature
        callback_fn = partial(generation_callback_wrapper, progress_callback=progress_callback, loop=loop)

    return pipe(
        prompt=prompt,
        negative_prompt=negative_prompt,
        num_inference_steps=steps,
        guidance_scale=cfg_scale,
        generator=generator,
        callback_on_step_end=callback_fn
    ).images[0]

async def generate_local(request, progress_callback=None):
    """Handles generation using the local GPU and diffusers."""
    print("[Local] Processing LOCAL request...")
    if not request.checkpoint:
        print("[Local] Error: No checkpoint model selected.")
        raise HTTPException(status_code=400, detail="No checkpoint model selected.")

    # Validate prompt
    if not request.prompt or request.prompt.strip() == "":
        print("[Local] Error: Prompt is empty.")
        raise HTTPException(status_code=400, detail="Prompt cannot be empty.")
        
    try:
        # Normalize the LoRA parameter - convert string "none" or None to None
        lora_to_load = None
        if request.lora and request.lora.lower() != "none":
            lora_to_load = request.lora
        
        print(f"[Local] Request: checkpoint={request.checkpoint}, lora={lora_to_load}")
        
        # Load the model (this handles caching intelligently)
        # Note: loading needs to happen in main thread or carefully handled with CUDA context.
        # Ideally we load in main thread (here) before offloading generation.
        pipe = load_local_model(request.checkpoint, lora_name=lora_to_load)
        
        # Now handle LoRA loading if needed
        if PEFT_AVAILABLE and lora_to_load and app_state["current_lora"] != lora_to_load:
            lora_path = os.path.join(LORAS_DIR, lora_to_load)
            if not os.path.exists(lora_path):
                print(f"[Local] Error: LoRA file not found: {lora_to_load}")
                raise HTTPException(status_code=404, detail=f"LoRA file not found: {lora_to_load}")
            
            print(f"[Local] Loading LoRA: {lora_to_load}")
            pipe.load_lora_weights(lora_path)
            app_state["current_lora"] = lora_to_load
            print("[Local] LoRA loaded successfully.")
        
        elif not PEFT_AVAILABLE and lora_to_load:
            print("[Local] Error: User selected a LoRA, but PEFT library is not installed.")
            raise HTTPException(status_code=400, detail="LoRA selected, but `peft` library is not installed.")
        
        # Setup generation parameters
        generator = torch.Generator(device=DEVICE)
        
        final_seed = request.seed
        if final_seed == 0:
            final_seed = torch.randint(0, 2**32 - 1, (1,)).item()
            
        generator.manual_seed(final_seed)
        
        num_steps = request.steps or 30
        
        # Handle negative prompt properly - use None if not provided
        neg_prompt = request.negative_prompt if request.negative_prompt else None
        
        print(f"[Local] Generating with steps={num_steps}, CFG={request.cfg_scale}, seed={final_seed}")
        print(f"[Local] Prompt: {request.prompt[:100]}...")  # Print first 100 chars
        
        # Run generation in a separate thread to avoid blocking the event loop (needed for WebSockets)
        loop = asyncio.get_running_loop()
        
        def blocking_generation():
            return run_pipeline(
                pipe, 
                request.prompt, 
                neg_prompt, 
                num_steps, 
                request.cfg_scale, 
                generator,
                progress_callback=progress_callback,
                loop=loop
            )
            
        image = await loop.run_in_executor(None, blocking_generation)
        
        print("[Local] Generation complete.")
        
        # Return the result
        return {
            "image": image,
            "seed": final_seed
        }

    except Exception as e:
        print(f"[Local] Error during local generation: {e}")
        # print(f"[Local] Error type: {type(e).__name__}")
        # import traceback
        # print(f"[Local] Traceback: {traceback.format_exc()}")
        
        # On any error, completely clear the cache
        print("[Local] Clearing all cached state due to error...")
        if app_state["pipe"] is not None:
            try:
                del app_state["pipe"]
            except:
                pass
        app_state["pipe"] = None
        app_state["current_model"] = None
        app_state["current_lora"] = None
        
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        
        raise HTTPException(status_code=500, detail=f"Local Generation Error: {str(e)}")
