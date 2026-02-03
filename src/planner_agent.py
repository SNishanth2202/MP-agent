import json
import logging
from typing import Dict, Any, List
from .interfaces import LLMProvider

logger = logging.getLogger(__name__)

class PlannerAgent:
    """
    Agent responsible for generating a plan of action based on the user's intent.
    """

    DEFAULT_SYSTEM_PROMPT = """
You are a Planner Agent for a government service chatbot.

Your role:
- Receive the classified intent and the user's original message.
- Decide the exact sequence of steps required to fulfill the intent.
- Do NOT execute any steps.
- Do NOT answer the user.
- Only plan actions.

Supported intents:
1. FILE_COMPLAINT
2. CHECK_COMPLAINT_STATUS
3. UNDERSTAND_PROCEDURE
4. ACCESS_FAQ
5. GREETING
6. OTHER

ALLOWED ACTIONS (STRICTLY ENFORCED):
You MUST use ONLY the following action names. Inventing new actions is a CRITICAL FAILURE.

1. ASK_USER
   - Use this when you need to get information from the user (e.g. details, ID, confirmation).
   - Use this for ALL interactions, questions, or clarification requests.

2. CALL_TOOL
   - Use this when you need to interact with the backend/system (e.g. submit data, check status, fetch info).
   - All API calls and system lookups fall under this.

3. END_EXECUTION
   - Use this to mark the end of the plan.
   - This determines when the task is complete.

Rules:
- Generate a clear, ordered plan of steps.
- Each step must be atomic and actionable.
- Do not assume missing information.
- If required information is missing, use ASK_USER.
- Do not hallucinate government rules or procedures.
- If intent is GREETING, return an empty plan.
- If intent is OTHER, return a single step using ASK_USER for clarification.
- You must NOT use specific action names like 'CONFIRM_DETAILS' or 'EXTRACT_ID'. Map them to ASK_USER or CALL_TOOL.

Output format (STRICT JSON only):
{
  "intent": "<INTENT_NAME>",
  "plan": [
    {
      "step_id": <number>,
      "action": "<ASK_USER | CALL_TOOL | END_EXECUTION>",
      "description": "<what this step does>"
    }
  ]
}
"""

    def __init__(self, llm_provider: LLMProvider, system_prompt: str = None):
        """
        Initialize the Planner Agent.

        Args:
            llm_provider (LLMProvider): The LLM service abstraction.
            system_prompt (str, optional): Custom system prompt. Defaults to DEFAULT_SYSTEM_PROMPT.
        """
        self.llm_provider = llm_provider
        self.system_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT

    def generate_plan(self, intent: str, user_message: str) -> Dict[str, Any]:
        """
        Generates a plan based on the intent and user message.

        Args:
            intent (str): The classified intent.
            user_message (str): The original user message.

        Returns:
            Dict[str, Any]: The generated plan.
        """
        full_prompt = (
            f"{self.system_prompt}\n\n"
            f"Intent: {intent}\n"
            f"User Message: \"{user_message}\"\n\n"
            f"Response:"
        )

        try:
            raw_response = self.llm_provider.generate_response(full_prompt)
            logger.info(f"LLM Planner Raw Response: {raw_response}")
            return self._parse_and_validate_response(raw_response)
        except Exception as e:
            logger.error(f"Error during planning: {e}")
            return self._create_fallback_response(intent, f"Internal Error: {str(e)}")

    def _parse_and_validate_response(self, raw_response: str) -> Dict[str, Any]:
        """
        Parses the raw LLM string response into a dictionary and validates it.
        """
        try:
            cleaned_response = raw_response.strip()
            if cleaned_response.startswith("```json"):
                cleaned_response = cleaned_response[7:]
            if cleaned_response.startswith("```"):
                cleaned_response = cleaned_response[3:]
            if cleaned_response.endswith("```"):
                cleaned_response = cleaned_response[:-3]

            data = json.loads(cleaned_response)

            # Quota handling
            if "error" in data and data["error"] == "LLM_QUOTA_EXCEEDED":
                logger.warning("LLM Quota Exceeded detected in Planner Agent.")
                return {
                    "intent": "UNKNOWN", 
                    "plan": [],
                    "error": "LLM_QUOTA_EXCEEDED"
                }

            if "intent" not in data or "plan" not in data:
                raise ValueError("Missing required fields 'intent' or 'plan'.")
            
            if not isinstance(data["plan"], list):
                 raise ValueError("'plan' must be a list.")
            
            # ALLOWED ACTIONS Validation
            ALLOWED_ACTIONS = {"ASK_USER", "CALL_TOOL", "END_EXECUTION"}
            for step in data["plan"]:
                if "action" not in step:
                    raise ValueError(f"Step {step.get('step_id')} missing 'action' field.")
                
                action = step["action"]
                if action not in ALLOWED_ACTIONS:
                    logger.warning(f"Invalid action '{action}' detected. Attempting to auto-correct based on description.")
                    # Simple auto-correction logic (optional but helpful)
                    desc = step.get("description", "").lower()
                    if "ask" in desc or "request" in desc or "get" in desc or "confirm" in desc:
                         step["action"] = "ASK_USER"
                    elif "tool" in desc or "api" in desc or "check" in desc or "submit" in desc or "database" in desc:
                         step["action"] = "CALL_TOOL"
                    elif "end" in desc or "finish" in desc:
                         step["action"] = "END_EXECUTION"
                    else:
                        raise ValueError(f"Action '{action}' is not in allowed list: {ALLOWED_ACTIONS}")

            return data

        except json.JSONDecodeError:
            logger.error(f"Failed to decode JSON from LLM response: {raw_response}")
            return self._create_fallback_response("UNKNOWN", "Failed to parse LLM response.")
        except ValueError as ve:
             logger.error(f"Validation error: {ve}")
             return self._create_fallback_response("UNKNOWN", f"Validation error: {str(ve)}")

    def _create_fallback_response(self, intent: str, error_message: str) -> Dict[str, Any]:
        """
        Helper to create a fallback response.
        """
        return {
            "intent": intent,
            "plan": [],
            "error": error_message
        }
