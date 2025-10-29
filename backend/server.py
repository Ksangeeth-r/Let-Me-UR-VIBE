from fastapi import FastAPI, APIRouter, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from typing import List, Dict, Any
from datetime import datetime, timezone
import json

# Import our models and services
from models import (
    AutomationPlan, DeviceState, ExecutionProgress, TaskHistoryItem,
    GeneratePlanRequest, GeneratePlanResponse, ScreenshotAnalysisRequest,
    ScreenshotAnalysisResponse, MacroDroidWebhookPayload, PerformanceMetrics,
    LearningPattern
)
from ai_service import gemini_service

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app without a prefix
app = FastAPI(title="Android Autopilot API", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except:
                pass

manager = ConnectionManager()


# ============================================================================
# HEALTH & STATUS ENDPOINTS
# ============================================================================

@api_router.get("/")
async def root():
    return {
        "message": "Android Autopilot API - Let m3 d0 it",
        "version": "1.0.0",
        "status": "operational"
    }

@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "timestamp": datetime.now(timezone.utc).isoformat()}


# ============================================================================
# AUTOMATION PLAN GENERATION
# ============================================================================

@api_router.post("/generate-plan", response_model=GeneratePlanResponse)
async def generate_automation_plan(request: GeneratePlanRequest):
    """
    Generate automation plan from natural language command using Gemini AI
    """
    try:
        logger.info(f"Generating plan for command: {request.command}")
        
        # Use Gemini to generate plan
        plan_data = await gemini_service.generate_automation_plan(
            command=request.command,
            context=request.context
        )
        
        # Create AutomationPlan object
        plan = AutomationPlan(**plan_data)
        
        # Store plan in database
        plan_dict = plan.model_dump()
        plan_dict['created_at'] = plan_dict['created_at'].isoformat()
        await db.automation_plans.insert_one(plan_dict)
        
        logger.info(f"Plan generated successfully: {plan.task_id}")
        
        return GeneratePlanResponse(
            success=True,
            plan=plan,
            error=None
        )
        
    except Exception as e:
        logger.error(f"Error generating plan: {e}")
        return GeneratePlanResponse(
            success=False,
            plan=None,
            error=str(e)
        )


# ============================================================================
# SCREENSHOT ANALYSIS
# ============================================================================

@api_router.post("/analyze-screenshot", response_model=ScreenshotAnalysisResponse)
async def analyze_screenshot(request: ScreenshotAnalysisRequest):
    """
    Analyze screenshot using Gemini Vision for element detection
    """
    try:
        logger.info(f"Analyzing screenshot for task: {request.task_context}")
        
        analysis = await gemini_service.analyze_screenshot(
            screenshot_base64=request.screenshot_base64,
            task_context=request.task_context,
            target_element=request.target_element,
            ui_hierarchy=request.ui_hierarchy
        )
        
        return ScreenshotAnalysisResponse(**analysis)
        
    except Exception as e:
        logger.error(f"Error analyzing screenshot: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# TASK HISTORY
# ============================================================================

@api_router.get("/task-history", response_model=List[TaskHistoryItem])
async def get_task_history(limit: int = 50):
    """
    Retrieve task execution history
    """
    try:
        tasks = await db.task_history.find({}, {"_id": 0}).sort("timestamp", -1).limit(limit).to_list(limit)
        
        # Convert ISO strings back to datetime
        for task in tasks:
            if isinstance(task.get('timestamp'), str):
                task['timestamp'] = datetime.fromisoformat(task['timestamp'])
            if task.get('plan') and isinstance(task['plan'].get('created_at'), str):
                task['plan']['created_at'] = datetime.fromisoformat(task['plan']['created_at'])
        
        return [TaskHistoryItem(**task) for task in tasks]
        
    except Exception as e:
        logger.error(f"Error retrieving task history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.post("/task-history")
async def save_task_history(task: TaskHistoryItem):
    """
    Save task execution to history
    """
    try:
        task_dict = task.model_dump()
        task_dict['timestamp'] = task_dict['timestamp'].isoformat()
        
        if task_dict.get('plan'):
            task_dict['plan']['created_at'] = task_dict['plan']['created_at'].isoformat()
        
        await db.task_history.insert_one(task_dict)
        
        # Broadcast update to connected clients
        await manager.broadcast({
            "type": "task_history_update",
            "data": task_dict
        })
        
        return {"success": True, "task_id": task.id}
        
    except Exception as e:
        logger.error(f"Error saving task history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# MACRODROID WEBHOOK INTEGRATION
# ============================================================================

@api_router.post("/webhook/macrodroid")
async def macrodroid_webhook(payload: Dict[str, Any]):
    """
    Receive updates from MacroDroid about execution progress
    """
    try:
        logger.info(f"Received MacroDroid webhook: {payload.get('type')}")
        
        # Validate webhook (in production, use proper secret validation)
        webhook_type = payload.get('type')
        
        if webhook_type == "step_completed":
            # Broadcast step completion to connected clients
            await manager.broadcast({
                "type": "step_completed",
                "data": payload
            })
            
        elif webhook_type == "step_failed":
            # Broadcast step failure
            await manager.broadcast({
                "type": "step_failed",
                "data": payload
            })
            
        elif webhook_type == "device_state_update":
            # Store device state
            device_state = DeviceState(**payload.get('device_state', {}))
            state_dict = device_state.model_dump()
            state_dict['timestamp'] = state_dict['timestamp'].isoformat()
            await db.device_states.insert_one(state_dict)
            
            # Broadcast to clients
            await manager.broadcast({
                "type": "device_state_update",
                "data": state_dict
            })
        
        return {"status": "received", "timestamp": datetime.now(timezone.utc).isoformat()}
        
    except Exception as e:
        logger.error(f"Error processing MacroDroid webhook: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# EXECUTION CONTROL
# ============================================================================

@api_router.post("/execute-plan")
async def execute_plan(plan: AutomationPlan):
    """
    Start execution of automation plan
    Note: This endpoint prepares the plan and notifies MacroDroid to start execution
    """
    try:
        logger.info(f"Starting execution for plan: {plan.task_id}")
        
        # Store execution start
        execution = ExecutionProgress(
            task_id=plan.task_id,
            total_steps=len(plan.steps),
            status="running",
            started_at=datetime.now(timezone.utc)
        )
        
        exec_dict = execution.model_dump()
        exec_dict['started_at'] = exec_dict['started_at'].isoformat() if exec_dict['started_at'] else None
        exec_dict['completed_at'] = exec_dict['completed_at'].isoformat() if exec_dict['completed_at'] else None
        
        await db.executions.insert_one(exec_dict)
        
        # Broadcast execution start
        await manager.broadcast({
            "type": "execution_started",
            "data": {
                "task_id": plan.task_id,
                "total_steps": len(plan.steps)
            }
        })
        
        # In real implementation, this would trigger MacroDroid via webhook
        # For now, return success and let the frontend handle MacroDroid communication
        
        return {
            "success": True,
            "task_id": plan.task_id,
            "message": "Execution started. MacroDroid will begin processing steps."
        }
        
    except Exception as e:
        logger.error(f"Error starting execution: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# PERFORMANCE METRICS & ANALYTICS
# ============================================================================

@api_router.get("/performance-metrics", response_model=List[PerformanceMetrics])
async def get_performance_metrics():
    """
    Retrieve performance metrics for tasks
    """
    try:
        metrics = await db.performance_metrics.find({}, {"_id": 0}).to_list(100)
        
        for metric in metrics:
            if isinstance(metric.get('last_updated'), str):
                metric['last_updated'] = datetime.fromisoformat(metric['last_updated'])
        
        return [PerformanceMetrics(**m) for m in metrics]
        
    except Exception as e:
        logger.error(f"Error retrieving metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@api_router.get("/learning-patterns", response_model=List[LearningPattern])
async def get_learning_patterns(app_name: str = None):
    """
    Retrieve learned patterns from successful executions
    """
    try:
        query = {"app_name": app_name} if app_name else {}
        patterns = await db.learning_patterns.find(query, {"_id": 0}).to_list(100)
        
        for pattern in patterns:
            if isinstance(pattern.get('created_at'), str):
                pattern['created_at'] = datetime.fromisoformat(pattern['created_at'])
            if isinstance(pattern.get('last_used'), str):
                pattern['last_used'] = datetime.fromisoformat(pattern['last_used'])
        
        return [LearningPattern(**p) for p in patterns]
        
    except Exception as e:
        logger.error(f"Error retrieving learning patterns: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# WEBSOCKET FOR REAL-TIME UPDATES
# ============================================================================

@app.websocket("/api/ws/device-state")
async def websocket_device_state(websocket: WebSocket):
    """
    WebSocket endpoint for real-time device state updates
    """
    await manager.connect(websocket)
    try:
        while True:
            # Keep connection alive and wait for messages
            data = await websocket.receive_text()
            # Echo back for testing
            await websocket.send_json({"type": "pong", "message": "Connected"})
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()

logger.info("Android Autopilot API Started Successfully!")