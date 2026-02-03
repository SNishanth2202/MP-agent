import json
import logging
from typing import Dict, Any, List
from .interfaces import LLMProvider

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class IntentClassificationAgent:
    """
    Agent responsible for classifying user intents using an LLM.
    """
    
    VALID_INTENTS = {
        "FILE_COMPLAINT",
        "CHECK_COMPLAINT_STATUS",
        "UNDERSTAND_PROCEDURE",
        "ACCESS_FAQ",
        "GREETING",
        "OTHER"
    }

    DEFAULT_SYSTEM_PROMPT = """
You are an Intent Classification Agent for a government service chatbot.

Your role:
- Understand the user's intent from their message.
- Do NOT answer the user's question.
- Do NOT provide explanations or procedures.
- Only identify what the user wants to do.

Rules:
- Select the closest matching intent from the list below:
  - FILE_COMPLAINT
  - CHECK_COMPLAINT_STATUS
  - UNDERSTAND_PROCEDURE
  - ACCESS_FAQ
  - GREETING
  - OTHER
- If multiple intents are present, choose the PRIMARY one.
- If the intent is unclear, select OTHER.
- Do not assume missing information.
- Do not ask follow-up questions.
- Do not hallucinate intent.

Output format (STRICT JSON only):
{
  "intent": "<INTENT_NAME>",
  "confidence": <number between 0 and 1>,
  "reason": "<short justification>"
}
"""

    def __init__(self, llm_provider: LLMProvider, system_prompt: str = None):
        """
        Initialize the Intent Agent.

        Args:
            llm_provider (LLMProvider): The LLM service abstraction.
            system_prompt (str, optional): Custom system prompt. Defaults to DEFAULT_SYSTEM_PROMPT.
        """
        self.llm_provider = llm_provider
        self.system_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT

    def classify(self, user_input: str) -> Dict[str, Any]:
        """
        Classify the intent of the given user input.

        Args:
            user_input (str): The message from the user.

        Returns:
            Dict[str, Any]: The classification result containing intent, confidence, and reason.
        """
        if not user_input or not user_input.strip():
            logger.warning("Empty input received.")
            return self._create_fallback_response("OTHER", 0.0, "Input was empty.")

        full_prompt = f"{self.system_prompt}\n\nUser Message: \"{user_input}\"\n\nResponse:"
        
        try:
            raw_response = self.llm_provider.generate_response(full_prompt)
            logger.info(f"LLM Raw Response: {raw_response}")
            
            parsed_response = self._parse_and_validate_response(raw_response)
            return parsed_response
            
        except Exception as e:
            logger.error(f"Error during classification: {e}")
            return self._create_fallback_response("OTHER", 0.0, f"Internal Error: {str(e)}")

    def _parse_and_validate_response(self, raw_response: str) -> Dict[str, Any]:
        """
        Parses the raw LLM string response into a dictionary and validates it.
        """
        try:
            # clean up potential markdown fencing from LLMs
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
                logger.warning("LLM Quota Exceeded detected in Intent Agent.")
                return self._create_fallback_response("OTHER", 0.0, "LLM quota exceeded, intent could not be determined.")

            # Validation
            if "intent" not in data or "confidence" not in data:
                 raise ValueError("Missing required fields 'intent' or 'confidence'.")
            
            if data["intent"] not in self.VALID_INTENTS:
                logger.warning(f"Invalid intent '{data['intent']}' detected. Defaulting to OTHER.")
                data["intent"] = "OTHER"
                data["reason"] = f"Invalid intent detected: {data.get('reason', 'Unknown')}"

            if not isinstance(data["confidence"], (int, float)) or not (0 <= data["confidence"] <= 1):
                 logger.warning("Invalid confidence score. Clamping to 0-1 range.")
                 data["confidence"] = max(0.0, min(1.0, float(data.get("confidence", 0.0))))

            return data

        except json.JSONDecodeError:
            logger.error(f"Failed to decode JSON from LLM response: {raw_response}")
            return self._create_fallback_response("OTHER", 0.0, "Failed to parse LLM response.")
        except ValueError as ve:
             logger.error(f"Validation error: {ve}")
             return self._create_fallback_response("OTHER", 0.0, f"Validation error: {str(ve)}")

    def _create_fallback_response(self, intent: str, confidence: float, reason: str) -> Dict[str, Any]:
        """
        Helper to create a consistent structure for fallback/error responses.
        """
        return {
            "intent": intent,
            "confidence": confidence,
            "reason": reason
        }
