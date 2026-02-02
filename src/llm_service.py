import json
from .interfaces import LLMProvider

class MockLLMProvider(LLMProvider):
    """
    A mock implementation of the LLMProvider for testing purposes.
    Returns predefined JSON responses based on keywords in the prompt.
    """

    def generate_response(self, prompt: str) -> str:
        """
        Simulates an LLM response.
        """
        prompt_lower = prompt.lower()

        # Check if this is a planning request
        if "planner agent" in prompt[:100].lower():
            return self._generate_plan_response(prompt_lower)
        
        # Check if this is a verifier request
        if "verifier agent" in prompt[:100].lower():
            return self._generate_verifier_response(prompt_lower)
        
        # Otherwise, assume classification request
        if "complaint" in prompt_lower and "file" in prompt_lower:
            return json.dumps({
                "intent": "FILE_COMPLAINT",
                "confidence": 0.95,
                "reason": "User explicitly mentioned filing a complaint."
            })
        elif "status" in prompt_lower:
            return json.dumps({
                "intent": "CHECK_COMPLAINT_STATUS",
                "confidence": 0.92,
                "reason": "User is asking for status."
            })
        elif "procedure" in prompt_lower or "how to" in prompt_lower:
            return json.dumps({
                "intent": "UNDERSTAND_PROCEDURE",
                "confidence": 0.88,
                "reason": "User wants to know the procedure."
            })
        elif "faq" in prompt_lower:
            return json.dumps({
                "intent": "ACCESS_FAQ",
                "confidence": 0.99,
                "reason": "User requested FAQs."
            })
        elif "hello" in prompt_lower or "hi" in prompt_lower:
            return json.dumps({
                "intent": "GREETING",
                "confidence": 0.98,
                "reason": "Standard greeting detected."
            })
        else:
            return json.dumps({
                "intent": "OTHER",
                "confidence": 0.5,
                "reason": "Intent clear but falls outside specific categories or is ambiguous."
            })

    def _generate_plan_response(self, prompt_lower: str) -> str:
        """
        Generates a mock plan based on the intent in the prompt.
        """
        if "intent: file_complaint" in prompt_lower:
            return json.dumps({
                "intent": "FILE_COMPLAINT",
                "plan": [
                    {"step_id": 1, "action": "ASK_USER", "description": "Ask for complaint details."},
                    {"step_id": 2, "action": "VALIDATE_INPUT", "description": "Validate user input."},
                    {"step_id": 3, "action": "SUBMIT_COMPLAINT", "description": "Submit to database."}
                ]
            })
        elif "intent: check_complaint_status" in prompt_lower:
             return json.dumps({
                "intent": "CHECK_COMPLAINT_STATUS",
                "plan": [
                    {"step_id": 1, "action": "ASK_USER", "description": "Ask for complaint ID."},
                    {"step_id": 2, "action": "QUERY_DB", "description": "Check status in DB."}
                ]
            })
        elif "intent: greeting" in prompt_lower:
             return json.dumps({
                "intent": "GREETING",
                "plan": []
            })
        else:
             return json.dumps({
                "intent": "OTHER",
                "plan": [
                    {"step_id": 1, "action": "ASK_CLARIFICATION", "description": "Ask user to clarify."}
                ]
            })

    def _generate_verifier_response(self, prompt_lower: str) -> str:
        """
        Generates a mock verification response.
        """
        # If the context shows a successful submission or valid input, approve.
        if "complaint filed successfully" in prompt_lower or "valid\": true" in prompt_lower:
            return json.dumps({
                "decision": "APPROVED",
                "reason": "Action successfully completed and tool output is valid.",
                "final_message_to_user": None # Use original
            })
        
        # If it's asking for user input, approve.
        if "action_taken\": \"ask_user" in prompt_lower:
             return json.dumps({
                "decision": "APPROVED",
                "reason": "Safe to ask user for information.",
                "final_message_to_user": None
            })
            
        # Example rejection logic (mock): if tool failed
        if "error" in prompt_lower or "invalid input" in prompt_lower:
             return json.dumps({
                "decision": "APPROVED", # Even errors are 'approved' to be shown to user if they are handled gracefully
                "reason": "Error message is appropriate to show to user.",
                "final_message_to_user": None
            })
            
        return json.dumps({
                "decision": "APPROVED",
                "reason": "Default safe approval for mock.",
                "final_message_to_user": None
            })
