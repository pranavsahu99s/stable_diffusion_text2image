import os
import httpx
import base64
from fastapi import HTTPException
# We will define the Pydantic model in a central place or import it if needed, 
# but for service functions, good practice is to take arguments or the Pydantic model itself.
# To avoid circular imports, let's accept the request object or dict, assuming the request model is defined in the router.
# Or better, define shared schemas in a schemas.py. For now, I'll pass the request object but I need the type hint.
# I will create a schemas.py first or just use "Any" for strict typing later.
# Actually, let's keep it simple and just accept the specific parameters or the request object if I can import it.
# Ideally schemas should be in app/schemas.py. Let's create that quickly.
# But for now I'll just rely on the router passing the data.

STABILITY_API_KEY = os.getenv("STABILITY_API_KEY")
STABILITY_API_HOST = "https://api.stability.ai"

async def generate_cloud(request):
    """
    Handles generation using the Stability AI Cloud API.
    'request' is expected to be an instance of GenerationRequest from schemas.
    """
    # Use key from request if provided, otherwise fallback to env
    api_key = request.api_key or STABILITY_API_KEY
    
    if not api_key:
        raise HTTPException(status_code=400, detail="STABILITY_API_KEY not configured. Please enter your API Key in Settings or configure the server.")

    print("[Cloud] Processing CLOUD request...")

    # Validate aspect ratio
    VALID_ASPECT_RATIOS = ["16:9", "1:1", "21:9", "2:3", "3:2", "4:5", "5:4", "9:16", "9:21"]
    if request.aspect_ratio not in VALID_ASPECT_RATIOS:
        raise HTTPException(status_code=400, detail=f"Invalid aspect_ratio: {request.aspect_ratio}")

    api_url = f"{STABILITY_API_HOST}/v2beta/stable-image/generate/sd3"

    headers = {
        "authorization": f"Bearer {api_key}",
        "accept": "image/*"
    }

    # Clamp cfg_scale to valid range (0-10)
    cfg_scale = min(float(request.cfg_scale), 10.0)

    form_data = {
        "prompt": request.prompt,
        "mode": "text-to-image",
        "aspect_ratio": request.aspect_ratio,
        "output_format": request.output_format,
        "model": "sd3-medium",
        "cfg_scale": str(cfg_scale),
    }

    # Add optional parameters only if valid
    if request.negative_prompt and request.negative_prompt.strip():
        form_data["negative_prompt"] = request.negative_prompt

    if request.seed and request.seed != 0:
        form_data["seed"] = str(request.seed)

    # Convert to multipart/form-data format
    files = {k: (None, str(v)) for k, v in form_data.items()}

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(api_url, headers=headers, files=files, timeout=120.0)

            if response.status_code == 200:
                print("[Cloud] Request successful.")
                # Get the seed from the response headers
                finish_reason = response.headers.get('finish-reason', 'UNKNOWN')
                api_seed = response.headers.get('seed', '0')
                
                if finish_reason == 'CONTENT_FILTERED':
                     print("[Cloud] Error: Generation failed due to Stability AI's content filter.")
                     raise HTTPException(status_code=400, detail="Generation failed due to Stability AI's content filter.")

                image_data = response.content
                
                return {
                    "image_data": image_data,
                    "seed": api_seed
                }
            else:
                try:
                    error_json = response.json()
                    detail = error_json.get("errors", [response.text])[0]
                except:
                    detail = response.text
                print(f"[Cloud] Error from Stability AI: {detail}")
                raise HTTPException(status_code=response.status_code, detail=f"Stability AI Error: {detail}")

        except httpx.ReadTimeout:
            print("[Cloud] Error: Gateway Timeout.")
            raise HTTPException(status_code=504, detail="Gateway Timeout: The request to Stability AI timed out.")
        except Exception as e:
            print(f"[Cloud] Generic error in cloud generation: {e}")
            raise HTTPException(status_code=500, detail=str(e))
