import json
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.core.db import get_session
from app.models import Task, TaskCreate, TaskRead, ProbeResult

router = APIRouter()

class TaskCreateRequest(TaskCreate):
    probe_result: Optional[Dict[str, Any]] = None
    config_obj: Optional[Dict[str, Any]] = None # Receive config as object

@router.post("/", response_model=TaskRead)
def create_task(task_req: TaskCreateRequest, session: Session = Depends(get_session)):
    # Prepare Task data
    task_data = task_req.dict(exclude={"probe_result", "config_obj", "config"})
    
    # Handle config
    merged_config: Dict[str, Any] = {}
    if task_req.config_obj:
        merged_config.update(task_req.config_obj)
    elif task_req.config:
        try:
            merged_config.update(json.loads(task_req.config))
        except Exception:
            task_data["config"] = task_req.config
    
    # If probe_result contains login_template, persist into config for downstream tasks
    if task_req.probe_result:
        login_template = task_req.probe_result.get("login_template")
        if login_template:
            merged_config.setdefault("login_template", login_template)

    if merged_config:
        task_data["config"] = json.dumps(merged_config)
        
    db_task = Task(**task_data)
    session.add(db_task)
    session.commit()
    session.refresh(db_task)
    
    # Handle ProbeResult
    if task_req.probe_result:
        # Extract fields for ProbeResult
        llm_analysis_data = task_req.probe_result.get("llm_analysis", {})
        analysis_bundle = {
            "analysis": llm_analysis_data.get("analysis") if isinstance(llm_analysis_data, dict) else None,
            "llm_analysis": llm_analysis_data,
            "html": task_req.probe_result.get("html"),
            "console_logs": task_req.probe_result.get("console_logs"),
            "network_logs": task_req.probe_result.get("network_logs"),
            "active_probe": task_req.probe_result.get("active_probe"),
            "login_template": task_req.probe_result.get("login_template"),
        }
        pr_data = {
            "task_id": db_task.id,
            "feasibility_level": task_req.probe_result.get("feasibility_level", "Unknown"),
            "detected_fields": json.dumps(task_req.probe_result.get("detected_fields", [])),
            "screenshot_path": task_req.probe_result.get("screenshot"), # Storing data URI for now
            "analysis_data": json.dumps(analysis_bundle)
        }
        probe_res = ProbeResult(**pr_data)
        session.add(probe_res)
        session.commit()
        
    return db_task

@router.get("/", response_model=List[TaskRead])
def read_tasks(offset: int = 0, limit: int = 100, session: Session = Depends(get_session)):
    tasks = session.exec(select(Task).offset(offset).limit(limit)).all()
    return tasks

class TaskReadWithDetails(TaskRead):
    probe_result: Optional[ProbeResult] = None

@router.get("/{task_id}", response_model=TaskReadWithDetails)
def read_task(task_id: int, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    # Fetch probe result
    probe_result = session.exec(select(ProbeResult).where(ProbeResult.task_id == task_id)).first()
    
    # Create response manually to ensure fields match
    return TaskReadWithDetails(**task.dict(), probe_result=probe_result)
