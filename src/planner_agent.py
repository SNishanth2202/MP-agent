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

Rules:
- Generate a clear, ordered plan of steps.
- Each step must be atomic and actionable.
- Do not assume missing information.
- If required information is missing, include a step to ask the user.
- Do not hallucinate government rules or procedures.
- If intent is GREETING, return an empty plan.
- If intent is OTHER, return a single step to ask the user for clarification.

Output format (STRICT JSON only):
{
  "intent": "<INTENT_NAME>",
  "plan": [
    {
      "step_id": <number>,
      "action": "<ACTION_NAME>",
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

            if "intent" not in data or "plan" not in data:
                raise ValueError("Missing required fields 'intent' or 'plan'.")
            
            if not isinstance(data["plan"], list):
                 raise ValueError("'plan' must be a list.")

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
