
import logging
import requests
import json

logger = logging.getLogger(__name__)

API_BASE_URL = "http://localhost:3000"

class ToolService:
    """
    Registry of available tools for the Executor Agent.
    Now connected to the real backend via API.
    """

    @staticmethod
    def submit_complaint(data: dict) -> dict:
        """
        Submits a complaint to the backend API.
        """
        logger.info(f"Submitting complaint to API: {data}")
        
        # Prepare payload matching the API expectation
        # The agent might just pass 'text', we need to structure it 
        # OR we assume the agent already structured it?
        # Looking at executor_agent.py, it passes {"text": user_input}
        # But the API needs: citizen_name, mobile_number, department, etc.
        # This implies the Planner/Executor needs to be smarter or we mock the missing fields for now
        # so the 'store' part works for this demo.
        
        # For this turn's objective ("store, retrieve..."), we'll assume the agent 
        # gathers all info OR we hardcode defaults for the fields the simple Agent doesn't ask for yet.
        
        payload = {
            "citizen_name": data.get("citizen_name", "Anonymous Citizen"),
            "mobile_number": data.get("mobile_number", "9999999999"),
            "department": data.get("department", "Municipal Corporation"),
            "complaint_category": "General", # Default
            "description": data.get("text", "No description provided"),
            "location": {
                "district": "Indore",
                "ward": "01",
                "pincode": "452001"
            }
        }

        try:
            response = requests.post(f"{API_BASE_URL}/complaints", json=payload)
            if response.status_code == 201:
                res_json = response.json()
                return {
                    "status": "success", 
                    "complaint_id": res_json.get("complaint_id"), 
                    "message": "Complaint filed successfully."
                }
            else:
                 return {"status": "error", "message": f"API Error: {response.text}"}
        except Exception as e:
            logger.error(f"API Connection Error: {e}")
            return {"status": "error", "message": "Failed to connect to backend system."}

    @staticmethod
    def query_db(query: str) -> dict:
        """
        Queries the backend API for status.
        Query is expected to be a Complaint ID (CMP-XXXXXX).
        """
        logger.info(f"Querying API for: {query}")
        
        # Extract ID if embedded in text
        import re
        # Try finding CMP-.... pattern (case insensitive)
        # Matches CMP- followed by alphanumeric characters/hyphens until a space or non-word char
        match = re.search(r"(CMP-[A-Z0-9]+)", query, re.IGNORECASE)
        
        if not match:
             # Fallback: maybe they just gave the number "1001"
             match_num = re.search(r"\b(\d{4})\b", query)
             if match_num:
                 complaint_id = f"CMP-{match_num.group(1)}"
                 logger.info(f"ID inferred from number: {complaint_id}")
             else:
                 return {"status": "not_found", "message": f"Could not find a valid Complaint ID (e.g. CMP-1001) in your query: '{query}'"}
        else:
            complaint_id = match.group(1).upper()
        
        try:
            response = requests.get(f"{API_BASE_URL}/complaints/{complaint_id}")
            if response.status_code == 200:
                data = response.json()
                return {
                    "status": "found", 
                    "current_stage": data.get("status"), 
                    "details": data
                }
            elif response.status_code == 404:
                return {"status": "not_found", "message": f"Complaint ID '{complaint_id}' not found in system."}
            else:
                return {"status": "error", "message": "Error retrieving status."}
        except Exception as e:
            return {"status": "error", "message": "Failed to connect to backend system."}


    @staticmethod
    def validate_input(input_data: str) -> dict:
        """
        Simulates validating user input.
        """
        if not input_data or len(input_data) < 5:
            return {"valid": False, "error": "Input too short."}
        return {"valid": True}
