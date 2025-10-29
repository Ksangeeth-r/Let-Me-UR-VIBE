from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict, Any, Literal
from datetime import datetime, timezone
import uuid


class PrerequisiteCheck(BaseModel):
    """Prerequisite check for automation task"""
    check: str = Field(..., description="What is being checked")
    app: Optional[str] = Field(None, description="App related to this check")
    status: Literal['passed', 'failed', 'pending'] = Field('pending', description="Check status")


class ElementFindingStrategy(BaseModel):
    """Strategy for finding UI elements with priority and confidence"""
    method: Literal['text_exact', 'text_partial', 'resource_id', 'content_desc', 'ocr', 'ai_vision', 'coordinate'] = Field(..., description="Finding method")
    value: str = Field(..., description="Value to search for")
    priority: int = Field(..., description="Priority order (1 = highest)")
    confidence_threshold: float = Field(0.7, description="Minimum confidence to accept match")


class RetryConfig(BaseModel):
    """Retry configuration for automation steps"""
    max_attempts: int = Field(3, description="Maximum retry attempts")
    delay_ms: int = Field(1000, description="Delay between retries in milliseconds")
    backoff_multiplier: float = Field(1.5, description="Exponential backoff multiplier")


class VerificationConfig(BaseModel):
    """Verification configuration for steps"""
    method: Literal['screenshot', 'ui_hierarchy', 'ai_vision', 'ocr', 'element_presence'] = Field(..., description="Verification method")
    expected: str = Field(..., description="Expected result")
    confidence_threshold: float = Field(0.85, description="Minimum confidence for verification")


class AutomationStep(BaseModel):
    """Single step in automation plan"""
    id: int = Field(..., description="Step ID")
    action: Literal['click', 'type', 'swipe', 'open_app', 'wait', 'verify', 'scroll', 'back', 'home'] = Field(..., description="Action to perform")
    target: str = Field(..., description="Target element or location")
    description: str = Field(..., description="Human-readable description")
    value: Optional[str] = Field(None, description="Value for type action")
    timeout_ms: int = Field(5000, description="Timeout in milliseconds")
    smart_delay_ms: int = Field(2000, description="Adaptive delay based on device state")
    enable_visual_grounding: bool = Field(True, description="Use AI vision for element detection")
    screenshot_required: bool = Field(True, description="Take screenshot before action")
    ui_hierarchy_required: bool = Field(True, description="Capture UI hierarchy")
    finding_strategies: List[ElementFindingStrategy] = Field(default_factory=list, description="Element finding strategies")
    retry: Optional[RetryConfig] = Field(default_factory=RetryConfig, description="Retry configuration")
    verification: Optional[VerificationConfig] = Field(None, description="Verification after action")


class AutomationPlan(BaseModel):
    """Complete automation plan with steps and prerequisites"""
    model_config = ConfigDict(extra="ignore")
    
    task_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique task ID")
    command: str = Field(..., description="Original user command")
    confidence: float = Field(..., description="AI confidence in plan (0-1)")
    estimated_duration_seconds: int = Field(..., description="Estimated duration in seconds")
    requires_confirmation: bool = Field(True, description="Whether user confirmation is needed")
    prerequisites: List[PrerequisiteCheck] = Field(default_factory=list, description="Prerequisites to check")
    steps: List[AutomationStep] = Field(..., description="Automation steps")
    app_context: Optional[str] = Field(None, description="Primary app for this automation")
    requires_permissions: List[str] = Field(default_factory=list, description="Required Android permissions")
    rollback_plan: Optional[str] = Field(None, description="How to rollback if something fails")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class DeviceState(BaseModel):
    """Current state of the Android device"""
    cpu_usage: float = Field(..., description="CPU usage percentage")
    battery_level: int = Field(..., description="Battery level percentage")
    charging: bool = Field(..., description="Is device charging")
    network_connected: bool = Field(..., description="Is network connected")
    network_type: str = Field(..., description="Network type (WiFi, 4G, 5G)")
    network_speed: str = Field(..., description="Network speed (Slow, Medium, Fast)")
    available_memory_mb: int = Field(..., description="Available memory in MB")
    total_memory_mb: int = Field(..., description="Total memory in MB")
    memory_usage_percent: float = Field(..., description="Memory usage percentage")
    screen_on: bool = Field(True, description="Is screen on")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ExecutionProgress(BaseModel):
    """Progress of automation execution"""
    task_id: str = Field(..., description="Task ID being executed")
    current_step_index: Optional[int] = Field(None, description="Current step index")
    current_step_description: Optional[str] = Field(None, description="Current step description")
    total_steps: int = Field(..., description="Total number of steps")
    status: Literal['idle', 'running', 'paused', 'completed', 'failed'] = Field('idle', description="Execution status")
    error_message: Optional[str] = Field(None, description="Error message if failed")
    completed_steps: List[int] = Field(default_factory=list, description="List of completed step IDs")
    failed_steps: List[int] = Field(default_factory=list, description="List of failed step IDs")
    started_at: Optional[datetime] = Field(None, description="When execution started")
    completed_at: Optional[datetime] = Field(None, description="When execution completed")
    duration_seconds: Optional[float] = Field(None, description="Execution duration")


class TaskHistoryItem(BaseModel):
    """Historical record of executed task"""
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="History item ID")
    task_id: str = Field(..., description="Associated task ID")
    command: str = Field(..., description="Original command")
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    status: Literal['success', 'failed', 'partial', 'pending'] = Field(..., description="Task status")
    plan: Optional[AutomationPlan] = Field(None, description="Automation plan used")
    execution_progress: Optional[ExecutionProgress] = Field(None, description="Final execution state")
    success_rate: Optional[float] = Field(None, description="Success rate (0-1)")
    lessons_learned: Optional[str] = Field(None, description="What was learned from this execution")


class MacroDroidWebhookPayload(BaseModel):
    """Payload sent to MacroDroid webhook"""
    type: Literal['execute_step_advanced', 'get_device_state', 'capture_screenshot', 'stop_execution'] = Field(..., description="Command type")
    task_id: str = Field(..., description="Task ID")
    step: Optional[AutomationStep] = Field(None, description="Step to execute")
    secret: str = Field(..., description="Webhook secret for authentication")


class ScreenshotAnalysisRequest(BaseModel):
    """Request for screenshot analysis"""
    screenshot_base64: str = Field(..., description="Base64 encoded screenshot")
    task_context: str = Field(..., description="What we're trying to do")
    target_element: Optional[str] = Field(None, description="Element we're looking for")
    ui_hierarchy: Optional[Dict[str, Any]] = Field(None, description="UI hierarchy data")


class ScreenshotAnalysisResponse(BaseModel):
    """Response from screenshot analysis"""
    elements_found: List[Dict[str, Any]] = Field(..., description="Elements detected")
    confidence: float = Field(..., description="Overall confidence")
    suggested_action: Optional[str] = Field(None, description="Suggested next action")
    ocr_text: Optional[str] = Field(None, description="Extracted OCR text")
    visual_grounding: List[Dict[str, Any]] = Field(default_factory=list, description="Bounding boxes and coordinates")


class GeneratePlanRequest(BaseModel):
    """Request to generate automation plan"""
    command: str = Field(..., description="User command in natural language")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")


class GeneratePlanResponse(BaseModel):
    """Response with generated plan"""
    success: bool = Field(..., description="Whether plan was generated successfully")
    plan: Optional[AutomationPlan] = Field(None, description="Generated plan")
    error: Optional[str] = Field(None, description="Error message if failed")


class PerformanceMetrics(BaseModel):
    """Performance metrics for tasks"""
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    app_name: Optional[str] = Field(None, description="App being automated")
    total_tasks: int = Field(0, description="Total tasks executed")
    successful_tasks: int = Field(0, description="Successful tasks")
    failed_tasks: int = Field(0, description="Failed tasks")
    success_rate: float = Field(0.0, description="Success rate percentage")
    average_duration_seconds: float = Field(0.0, description="Average duration")
    common_failures: List[str] = Field(default_factory=list, description="Common failure patterns")
    improvement_suggestions: List[str] = Field(default_factory=list, description="AI-generated suggestions")
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LearningPattern(BaseModel):
    """Learned pattern from successful executions"""
    model_config = ConfigDict(extra="ignore")
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    app_name: str = Field(..., description="App for this pattern")
    action_type: str = Field(..., description="Type of action")
    pattern: Dict[str, Any] = Field(..., description="Pattern data")
    success_count: int = Field(1, description="How many times this pattern succeeded")
    average_timing_ms: int = Field(..., description="Average timing for this pattern")
    confidence: float = Field(..., description="Confidence in this pattern")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    last_used: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
