import json
import os
import time
import logging
from groq import Groq
from .interfaces import LLMProvider

logger = logging.getLogger(__name__)

class GroqLLMProvider(LLMProvider):
    """
    Implementation of LLMProvider using Groq's API.
    """

    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY is not set.")
        
        self.client = Groq(api_key=self.api_key)
        
        # Default to a efficient model
        self.model_name = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        logger.info(f"Using Groq model: {self.model_name}")

    def generate_response(self, prompt: str) -> str:
        """
        Generates a response using the Groq model.
        """
        try:
            chat_completion = self.client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
                model=self.model_name,
                temperature=0.1, # Low temperature for more deterministic JSON
                response_format={"type": "json_object"}, # Enforce JSON mode if supported
            )
            
            return chat_completion.choices[0].message.content

        except Exception as e:
            logger.error(f"Groq API Error: {e}")
            return json.dumps({
                "error": "LLM_API_ERROR",
                "details": str(e)
            })

class GeminiLLMProvider(LLMProvider):
    """
    Deprecated: Retained wrapper for backward compatibility or easy switching, 
    but effectively disabled/unused if logic switches to Groq.
    """
    def __init__(self, api_key: str = None):
        raise NotImplementedError("Gemini Provider is disabled. Use GroqLLMProvider.")

    def generate_response(self, prompt: str) -> str:
         pass

class MockLLMProvider(LLMProvider):
    """
    A mock implementation of the LLMProvider for testing purposes.
    """

    def generate_response(self, prompt: str) -> str:
        # (Mock implementation remains unchanged)
        # Simple heuristic to return valid JSON for tests
        prompt_lower = prompt.lower()
        if "planner agent" in prompt[:100].lower():
            return self._generate_plan_response(prompt_lower)
        if "verifier agent" in prompt[:100].lower():
            return self._generate_verifier_response(prompt_lower)
        
        if "complaint" in prompt_lower and "file" in prompt_lower:
            return json.dumps({"intent": "FILE_COMPLAINT", "confidence": 0.95, "reason": "User explicitly mentioned filing a complaint."})
        elif "status" in prompt_lower:
            return json.dumps({"intent": "CHECK_COMPLAINT_STATUS", "confidence": 0.92, "reason": "User is asking for status."})
        elif "procedure" in prompt_lower or "how to" in prompt_lower:
            return json.dumps({"intent": "UNDERSTAND_PROCEDURE", "confidence": 0.88, "reason": "User wants to know the procedure."})
        elif "faq" in prompt_lower:
            return json.dumps({"intent": "ACCESS_FAQ", "confidence": 0.99, "reason": "User requested FAQs."})
        elif "hello" in prompt_lower or "hi" in prompt_lower:
            return json.dumps({"intent": "GREETING", "confidence": 0.98, "reason": "Standard greeting detected."})
        else:
            return json.dumps({"intent": "OTHER", "confidence": 0.5, "reason": "Intent clear but falls outside specific categories or is ambiguous."})

    def _generate_plan_response(self, prompt_lower: str) -> str:
        if "intent: file_complaint" in prompt_lower:
            return json.dumps({
                "intent": "FILE_COMPLAINT",
                "plan": [
                    {"step_id": 1, "action": "ASK_USER", "description": "Ask for complaint details."},
                    {"step_id": 2, "action": "CALL_TOOL", "description": "Validate and submit the complaint."},
                    {"step_id": 3, "action": "END_EXECUTION", "description": "Finish the request."}
                ]
            })
        elif "intent: check_complaint_status" in prompt_lower:
             return json.dumps({
                "intent": "CHECK_COMPLAINT_STATUS",
                "plan": [
                    {"step_id": 1, "action": "ASK_USER", "description": "Ask for complaint ID."},
                    {"step_id": 2, "action": "CALL_TOOL", "description": "Check complaint status in the database."},
                    {"step_id": 3, "action": "END_EXECUTION", "description": "Finish the request."}
                ]
            })
        elif "intent: greeting" in prompt_lower:
             return json.dumps({"intent": "GREETING", "plan": []})
        else:
             return json.dumps({"intent": "OTHER", "plan": [{"step_id": 1, "action": "ASK_USER", "description": "Ask user to clarify."}]})

    def _generate_verifier_response(self, prompt_lower: str) -> str:
        if "complaint filed successfully" in prompt_lower or "valid\": true" in prompt_lower:
            return json.dumps({"decision": "APPROVED", "reason": "Action successfully completed.", "final_message_to_user": None})
        if "action_taken\": \"ask_user" in prompt_lower:
             return json.dumps({"decision": "APPROVED", "reason": "Safe to ask user.", "final_message_to_user": None})
        if "error" in prompt_lower or "invalid input" in prompt_lower:
             return json.dumps({"decision": "APPROVED", "reason": "Error message is appropriate.", "final_message_to_user": None})
        return json.dumps({"decision": "APPROVED", "reason": "Default safe approval.", "final_message_to_user": None})
