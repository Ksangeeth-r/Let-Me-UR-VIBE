import os
import json
import base64
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent
import logging

load_dotenv()

logger = logging.getLogger(__name__)

# Get API key with fallback
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')


class GeminiVisionService:
    """Service for Gemini Pro Vision AI analysis"""
    
    def __init__(self):
        self.api_key = EMERGENT_LLM_KEY
        if not self.api_key:
            logger.warning("EMERGENT_LLM_KEY not found in environment")
    
    async def generate_automation_plan(self, command: str, context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Generate automation plan from natural language command using Gemini
        
        Args:
            command: Natural language command from user
            context: Additional context about device state, apps, etc.
        
        Returns:
            Dict with automation plan structure
        """
        try:
            # Create chat instance
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"plan_generation_{id(command)}",
                system_message=self._get_plan_generation_system_prompt()
            ).with_model("gemini", "gemini-2.0-flash")
            
            # Prepare context info
            context_str = ""
            if context:
                context_str = f"\n\nAdditional Context:\n{json.dumps(context, indent=2)}"
            
            # Create prompt
            prompt = f"""Analyze this automation command and generate a detailed execution plan:

Command: "{command}"{context_str}

Generate a complete automation plan following this EXACT JSON structure.

CRITICAL REQUIREMENTS:
1. Use ONLY these action types: "click", "type", "swipe", "open_app", "wait", "verify", "scroll", "back", "home"
2. Use ONLY these finding methods: "text_exact", "text_partial", "resource_id", "content_desc", "ocr", "ai_vision", "coordinate"
3. Each finding_strategy MUST have "value" field (even coordinate uses "x,y" format)
4. Include 5+ finding_strategies per step
5. verification.method MUST be: "screenshot", "ui_hierarchy", "ai_vision", "ocr", or "element_presence"

EXAMPLE OUTPUT (follow this structure exactly):
{{
    "confidence": 0.95,
    "estimated_duration_seconds": 15,
    "app_context": "WhatsApp",
    "requires_permissions": ["android.permission.READ_CONTACTS"],
    "prerequisites": [
        {{
            "check": "app_installed",
            "app": "WhatsApp",
            "status": "pending"
        }}
    ],
    "steps": [
        {{
            "id": 0,
            "action": "open_app",
            "target": "WhatsApp",
            "description": "Open WhatsApp application",
            "value": null,
            "timeout_ms": 5000,
            "smart_delay_ms": 2000,
            "enable_visual_grounding": true,
            "screenshot_required": true,
            "ui_hierarchy_required": true,
            "finding_strategies": [
                {{
                    "method": "text_exact",
                    "value": "WhatsApp",
                    "priority": 1,
                    "confidence_threshold": 0.95
                }},
                {{
                    "method": "resource_id",
                    "value": "com.whatsapp:id/launcher",
                    "priority": 2,
                    "confidence_threshold": 0.90
                }},
                {{
                    "method": "content_desc",
                    "value": "WhatsApp",
                    "priority": 3,
                    "confidence_threshold": 0.90
                }},
                {{
                    "method": "ai_vision",
                    "value": "green WhatsApp icon",
                    "priority": 4,
                    "confidence_threshold": 0.85
                }},
                {{
                    "method": "ocr",
                    "value": "WhatsApp",
                    "priority": 5,
                    "confidence_threshold": 0.75
                }},
                {{
                    "method": "coordinate",
                    "value": "100,200",
                    "priority": 6,
                    "confidence_threshold": 0.70
                }}
            ],
            "retry": {{
                "max_attempts": 3,
                "delay_ms": 1000,
                "backoff_multiplier": 1.5
            }},
            "verification": {{
                "method": "ai_vision",
                "expected": "WhatsApp home screen visible",
                "confidence_threshold": 0.85
            }}
        }}
    ],
    "rollback_plan": "Press back button to exit"
}}

Now generate the plan for the command above. Return ONLY the JSON object, no markdown formatting."""

            # Send message
            user_message = UserMessage(text=prompt)
            response = await chat.send_message(user_message)
            
            # Parse response
            response_text = response.strip()
            
            # Remove markdown code blocks if present
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            response_text = response_text.strip()
            
            plan = json.loads(response_text)
            plan['command'] = command
            
            return plan
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse plan JSON: {e}")
            return self._get_fallback_plan(command)
        except Exception as e:
            logger.error(f"Error generating plan: {e}")
            return self._get_fallback_plan(command)
    
    async def analyze_screenshot(
        self, 
        screenshot_base64: str, 
        task_context: str,
        target_element: Optional[str] = None,
        ui_hierarchy: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Analyze screenshot using Gemini Vision for element detection
        
        Args:
            screenshot_base64: Base64 encoded screenshot
            task_context: What we're trying to accomplish
            target_element: Specific element we're looking for
            ui_hierarchy: UI hierarchy data from Android
        
        Returns:
            Dict with analysis results including elements found, confidence, suggestions
        """
        try:
            # Create chat instance
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"screenshot_analysis_{id(screenshot_base64[:20])}",
                system_message=self._get_screenshot_analysis_system_prompt()
            ).with_model("gemini", "gemini-2.0-flash")
            
            # Prepare prompt
            ui_info = ""
            if ui_hierarchy:
                ui_info = f"\n\nUI Hierarchy:\n{json.dumps(ui_hierarchy, indent=2)}"
            
            target_info = ""
            if target_element:
                target_info = f"\n\nTarget Element: {target_element}"
            
            prompt = f"""Analyze this Android screenshot for UI automation.

Task Context: {task_context}{target_info}{ui_info}

Provide detailed analysis in JSON format:
{{
    "elements_found": [
        {{
            "element_type": "button",
            "text": "Send",
            "confidence": 0.95,
            "bounding_box": {{"x": 800, "y": 1200, "width": 100, "height": 50}},
            "clickable": true,
            "resource_id": "com.example:id/send_button"
        }}
    ],
    "confidence": 0.92,
    "suggested_action": "Click the 'Send' button at coordinates (850, 1225)",
    "ocr_text": "Extracted text from screen",
    "visual_grounding": [
        {{
            "label": "Send Button",
            "coordinates": {{"x": 850, "y": 1225}},
            "confidence": 0.95
        }}
    ],
    "ui_state": "Chat screen with message input field visible",
    "success_indicators": ["Message sent confirmation", "Checkmark visible"]
}}

Return ONLY valid JSON, no markdown."""

            # Create image content
            image_content = ImageContent(image_base64=screenshot_base64)
            
            # Send message with image
            user_message = UserMessage(
                text=prompt,
                file_contents=[image_content]
            )
            
            response = await chat.send_message(user_message)
            
            # Parse response
            response_text = response.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            response_text = response_text.strip()
            
            analysis = json.loads(response_text)
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing screenshot: {e}")
            return {
                "elements_found": [],
                "confidence": 0.0,
                "suggested_action": None,
                "ocr_text": None,
                "visual_grounding": []
            }
    
    async def verify_execution_step(
        self,
        before_screenshot_base64: str,
        after_screenshot_base64: str,
        expected_outcome: str
    ) -> Dict[str, Any]:
        """
        Verify if an execution step succeeded by comparing screenshots
        
        Args:
            before_screenshot_base64: Screenshot before action
            after_screenshot_base64: Screenshot after action
            expected_outcome: What we expected to happen
        
        Returns:
            Dict with verification results
        """
        try:
            chat = LlmChat(
                api_key=self.api_key,
                session_id=f"verification_{id(expected_outcome)}",
                system_message="You are an expert at verifying Android UI automation results."
            ).with_model("gemini", "gemini-2.0-flash")
            
            prompt = f"""Compare these two screenshots (before and after an action).

Expected Outcome: {expected_outcome}

Analyze:
1. What changed between the screenshots?
2. Was the expected outcome achieved?
3. Confidence level (0-1)
4. Any unexpected changes?

Return JSON:
{{
    "success": true,
    "confidence": 0.95,
    "changes_detected": ["Navigation occurred", "New screen loaded"],
    "expected_outcome_achieved": true,
    "unexpected_changes": [],
    "recommendation": "Continue to next step"
}}"""

            # Create image contents for both screenshots
            before_image = ImageContent(image_base64=before_screenshot_base64)
            after_image = ImageContent(image_base64=after_screenshot_base64)
            
            user_message = UserMessage(
                text=prompt,
                file_contents=[before_image, after_image]
            )
            
            response = await chat.send_message(user_message)
            
            response_text = response.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            response_text = response_text.strip()
            
            result = json.loads(response_text)
            return result
            
        except Exception as e:
            logger.error(f"Error verifying step: {e}")
            return {
                "success": False,
                "confidence": 0.0,
                "changes_detected": [],
                "expected_outcome_achieved": False,
                "unexpected_changes": [],
                "recommendation": "Retry with different strategy"
            }
    
    def _get_plan_generation_system_prompt(self) -> str:
        """System prompt for plan generation"""
        return """You are an expert Android automation AI with 95%+ accuracy. Your job is to convert natural language commands into precise, executable automation plans.

Key Principles:
1. **Multi-Strategy Approach**: Provide 5+ ways to find each element (text matching, IDs, AI vision, OCR, coordinates)
2. **Adaptive Timing**: Adjust delays based on device state and action complexity
3. **Self-Correction**: Include verification steps and rollback plans
4. **Learning**: Consider patterns from successful past executions
5. **Granular Steps**: Break complex tasks into simple, testable steps
6. **Error Recovery**: Add retry logic with exponential backoff

CRITICAL: Your JSON output MUST exactly match this structure:

ALLOWED ACTION TYPES (Literal values only):
- "click", "type", "swipe", "open_app", "wait", "verify", "scroll", "back", "home"

ALLOWED FINDING STRATEGY METHODS (Literal values only):
- "text_exact", "text_partial", "resource_id", "content_desc", "ocr", "ai_vision", "coordinate"

ALLOWED VERIFICATION METHODS (Literal values only):
- "screenshot", "ui_hierarchy", "ai_vision", "ocr", "element_presence"

EXACT JSON STRUCTURE REQUIRED:
{
    "confidence": 0.95,
    "estimated_duration_seconds": 15,
    "app_context": "WhatsApp",
    "requires_permissions": ["android.permission.READ_CONTACTS"],
    "prerequisites": [
        {
            "check": "app_installed",
            "app": "WhatsApp",
            "status": "pending"
        }
    ],
    "steps": [
        {
            "id": 0,
            "action": "open_app",
            "target": "WhatsApp",
            "description": "Open WhatsApp application",
            "value": null,
            "timeout_ms": 5000,
            "smart_delay_ms": 2000,
            "enable_visual_grounding": true,
            "screenshot_required": true,
            "ui_hierarchy_required": true,
            "finding_strategies": [
                {
                    "method": "text_exact",
                    "value": "WhatsApp",
                    "priority": 1,
                    "confidence_threshold": 0.95
                },
                {
                    "method": "resource_id",
                    "value": "com.whatsapp:id/app_icon",
                    "priority": 2,
                    "confidence_threshold": 0.90
                },
                {
                    "method": "ai_vision",
                    "value": "WhatsApp icon",
                    "priority": 3,
                    "confidence_threshold": 0.85
                },
                {
                    "method": "ocr",
                    "value": "WhatsApp",
                    "priority": 4,
                    "confidence_threshold": 0.75
                },
                {
                    "method": "coordinate",
                    "value": "100,200",
                    "priority": 5,
                    "confidence_threshold": 0.70
                }
            ],
            "retry": {
                "max_attempts": 3,
                "delay_ms": 1000,
                "backoff_multiplier": 1.5
            },
            "verification": {
                "method": "ai_vision",
                "expected": "WhatsApp home screen visible",
                "confidence_threshold": 0.85
            }
        }
    ],
    "rollback_plan": "Press back button 3 times to exit"
}

MANDATORY RULES:
1. ALL steps MUST have "finding_strategies" array with at least 5 strategies
2. Each strategy MUST have "method", "value", "priority", "confidence_threshold"
3. "value" field is ALWAYS required (even for coordinate: use "x,y" format)
4. "action" MUST be one of: click, type, swipe, open_app, wait, verify, scroll, back, home
5. "method" MUST be one of: text_exact, text_partial, resource_id, content_desc, ocr, ai_vision, coordinate
6. For "type" action, include "value" field with the text to type
7. For "verification", use ONLY: screenshot, ui_hierarchy, ai_vision, ocr, element_presence
8. "retry" object should always be included
9. "verification" is optional but recommended for critical steps
10. Return ONLY valid JSON, no markdown code blocks

Your plans should be executable on Android devices via accessibility services and achieve 95%+ success rate."""
    
    def _get_screenshot_analysis_system_prompt(self) -> str:
        """System prompt for screenshot analysis"""
        return """You are an expert at analyzing Android UI screenshots for automation purposes.

Your tasks:
1. Identify all interactive elements (buttons, inputs, etc.)
2. Extract text using OCR
3. Provide precise coordinates for elements
4. Suggest the best action to take
5. Estimate confidence levels
6. Consider accessibility IDs and UI hierarchy

Be precise with coordinates and provide high confidence ratings only when you're certain."""
    
    def _get_fallback_plan(self, command: str) -> Dict[str, Any]:
        """Fallback plan when AI generation fails"""
        return {
            "command": command,
            "confidence": 0.5,
            "estimated_duration_seconds": 10,
            "app_context": "Unknown",
            "requires_permissions": [],
            "prerequisites": [
                {
                    "check": "manual_verification_needed",
                    "status": "pending"
                }
            ],
            "steps": [
                {
                    "id": 0,
                    "action": "wait",
                    "target": "manual_intervention",
                    "description": f"Manual intervention needed for: {command}",
                    "timeout_ms": 5000,
                    "smart_delay_ms": 2000,
                    "finding_strategies": []
                }
            ],
            "rollback_plan": "No automatic rollback available"
        }


# Global service instance
gemini_service = GeminiVisionService()
