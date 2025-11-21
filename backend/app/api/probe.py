from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.probe import probe_service

router = APIRouter()

class ProbeRequest(BaseModel):
    url: str

class ProbeResponse(BaseModel):
    feasibility_level: str
    detected_fields: list = []
    screenshot: str | None = None
    active_probe: dict | None = None
    llm_analysis: dict | None = None
    html: str | None = None
    console_logs: list | None = None
    network_logs: list | None = None
    login_template: dict | None = None
    error: str | None = None

@router.post("/", response_model=ProbeResponse)
async def probe_url(request: ProbeRequest):
    result = await probe_service.probe_url(request.url)
    # Ensure required fields exist to satisfy response model
    result.setdefault("detected_fields", [])
    result.setdefault("active_probe", {})
    result.setdefault("login_template", None)
    return result
