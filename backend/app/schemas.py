from pydantic import BaseModel
from typing import Optional

class GenerationRequest(BaseModel):
    mode: str
    prompt: str
    negative_prompt: Optional[str] = ""
    # Cloud options
    style_preset: Optional[str] = None
    aspect_ratio: Optional[str] = None
    output_format: Optional[str] = "jpeg"
    # Local options
    checkpoint: Optional[str] = None
    lora: Optional[str] = None
    # Shared options
    cfg_scale: float
    seed: int
    steps: Optional[int] = 30 # Steps for local, not used for cloud
    client_id: Optional[str] = None # For WebSocket progress updates
    api_key: Optional[str] = None # For Cloud API Key override
