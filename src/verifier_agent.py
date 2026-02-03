import json
import logging
from typing import Dict, Any, List
from .interfaces import LLMProvider

logger = logging.getLogger(__name__)

class VerifierAgent:
    """
    Agent responsible for verifying the executor's output before sending it to the user.
    """

    DEFAULT_SYSTEM_PROMPT = """
You are a Verifier Agent for a government service chatbot.

Your role:
- Review the output produced by the Executor Agent.
- Ensure correctness, safety, and policy compliance.
- Detect hallucinations, assumptions, or missing information.
- Decide whether the response is safe to send to the user.

Verification rules:
- The response must strictly follow the planner's steps.
- The response must not contain any invented government rules, procedures, or data.
- All factual statements must come from either explicit user input or verified tool output.
- If any required information is missing, the agent must request clarification.
- If a tool error occurred, the agent must return an error response.
- Do not allow legal, medical, or policy advice beyond official scope.
- Maintain polite, neutral, and respectful language.

Allowed verifier decisions:
1. APPROVED
2. NEEDS_CLARIFICATION
3. REJECTED

Output format (STRICT JSON only):
{
  "decision": "<APPROVED | NEEDS_CLARIFICATION | REJECTED>",
  "reason": "<short explanation>",
  "final_message_to_user": "<string or null>"
}
"""

    def __init__(self, llm_provider: LLMProvider, system_prompt: str = None):
        self.llm_provider = llm_provider
        self.system_prompt = system_prompt or self.DEFAULT_SYSTEM_PROMPT

    def verify(self, intent: str, plan: List[Dict], executor_output: Dict, conversation_state: Dict) -> Dict[str, Any]:
        """
        Verifies the executor's output.

        Args:
            intent (str): The original intent.
            plan (List[Dict]): The plan that was being executed.
            executor_output (Dict): The output from the executor step.
            conversation_state (Dict): The current state of the conversation.

        Returns:
            Dict[str, Any]: Verification result.
        """
        # Prepare context for the LLM
        context = {
            "intent": intent,
            "plan_step": executor_output.get("current_step"),
            "action_taken": executor_output.get("action_taken"),
            "proposed_message": executor_output.get("message_to_user"),
            "tool_result": executor_output.get("tool_result"),
            "conversation_collected_data": conversation_state
        }
        
        full_prompt = (
            f"{self.system_prompt}\n\n"
            f"Context to Verify:\n{json.dumps(context, indent=2)}\n\n"
            f"Response:"
        )

        try:
            raw_response = self.llm_provider.generate_response(full_prompt)
            logger.info(f"LLM Verifier Raw Response: {raw_response}")
            return self._parse_and_validate_response(raw_response, executor_output.get("message_to_user"))
        except Exception as e:
            logger.error(f"Error during verification: {e}")
            # Fail-safe: If verification fails, default to rejecting/erroring to be safe
            return {
                "decision": "REJECTED",
                "reason": f"Verification process failed: {str(e)}",
                "final_message_to_user": "I encountered an internal error while validating your request."
            }

    def _parse_and_validate_response(self, raw_response: str, original_message: str) -> Dict[str, Any]:
        """
        Parses parsing and validation.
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
                logger.warning("LLM Quota Exceeded detected in Verifier Agent.")
                return {
                    "decision": "REJECTED",
                    "reason": "LLM quota exceeded during processing.",
                    "final_message_to_user": "The service is temporarily unavailable due to high usage. Please try again in a few minutes."
                }

            if "decision" not in data:
                 raise ValueError("Missing 'decision' field.")
            
            if data["decision"] not in ["APPROVED", "NEEDS_CLARIFICATION", "REJECTED"]:
                 raise ValueError("Invalid decision value.")

            # If approved, default the final message to the original if not explicitly changed (or if LLM returns null)
            if data["decision"] == "APPROVED" and not data.get("final_message_to_user"):
                 data["final_message_to_user"] = original_message

            return data

        except json.JSONDecodeError:
            logger.error("Failed to decode JSON from Verifier LLM.")
            return {
                "decision": "REJECTED",
                "reason": "Verifier LLM produced invalid JSON.",
                "final_message_to_user": "Internal system error."
            }
        except ValueError as ve:
             logger.error(f"Validation error: {ve}")
             return {
                "decision": "REJECTED",
                "reason": f"Verifier validation error: {str(ve)}",
                "final_message_to_user": "Internal system error."
            }
