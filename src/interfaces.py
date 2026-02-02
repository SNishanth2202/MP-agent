from abc import ABC, abstractmethod

class LLMProvider(ABC):
    """
    Abstract base class for LLM providers.
    Ensures that any LLM implementation (Mock, OpenAI, etc.) follows the same interface.
    """

    @abstractmethod
    def generate_response(self, prompt: str) -> str:
        """
        Generates a text response based on the given prompt.
        
        Args:
            prompt (str): The input text prompt for the LLM.
            
        Returns:
            str: The raw text response from the LLM.
        """
        pass
