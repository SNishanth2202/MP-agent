import logging
import random

logger = logging.getLogger(__name__)

class ToolService:
    """
    Registry of available tools for the Executor Agent.
    """

    @staticmethod
    def submit_complaint(data: dict) -> dict:
        """
        Simulates submitting a complaint to the backend.
        """
        complaint_id = f"CMP-{random.randint(1000, 9999)}"
        logger.info(f"Submitting complaint: {data} -> ID: {complaint_id}")
        return {"status": "success", "complaint_id": complaint_id, "message": "Complaint filed successfully."}

    @staticmethod
    def query_db(query: str) -> dict:
        """
        Simulates querying the database for status.
        """
        logger.info(f"Querying DB for: {query}")
        # Mock logic
        if "CMP-" in query:
            return {"status": "found", "current_stage": "Processing", "estimated_time": "2 days"}
        return {"status": "not_found", "message": "No record found with that ID."}

    @staticmethod
    def validate_input(input_data: str) -> dict:
        """
        Simulates validating user input.
        """
        if not input_data or len(input_data) < 5:
            return {"valid": False, "error": "Input too short."}
        return {"valid": True}
