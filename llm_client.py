import os
import streamlit as st
from openai import OpenAI
from typing import Optional
import time
from dotenv import load_dotenv



load_dotenv() 

class NVIDIAClient:
    """
    NVIDIA Nemotron-9B API client wrapper with error handling and retries.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the NVIDIA client.
        
        Args:
            api_key: NVIDIA API key. If None, will try to get from environment or Streamlit secrets.
        """
        self.api_key = api_key or self._get_api_key()
        
        if not self.api_key:
            raise ValueError("NVIDIA API key is required. Set it in environment variable 'NVIDIA_API_KEY' or Streamlit secrets.")
        
        self.client = OpenAI(
            base_url="https://integrate.api.nvidia.com/v1",
            api_key=self.api_key
        )
    
    def _get_api_key(self) -> Optional[str]:
        """Get API key only from environment variable (loaded from .env)."""
        api_key = os.getenv('NVIDIA_API_KEY')
        if os.getenv('DEBUG_MODE') == 'true':
            if api_key:
                print(f"[DEBUG] NVIDIA_API_KEY found: {api_key[:5]}***")
            else:
                print("[DEBUG] NVIDIA_API_KEY NOT found in environment.")
        return api_key
    
    def ask_llm(self, 
                prompt: str, 
                system_message: str = "/think",
                temperature: float = 0.6,
                max_tokens: int = 4096,
                max_retries: int = 3) -> str:
        """
        Send a prompt to the NVIDIA Nemotron model and get response.
        
        Args:
            prompt: User prompt to send
            system_message: System message (default uses thinking mode)
            temperature: Sampling temperature (0-1)
            max_tokens: Maximum tokens in response
            max_retries: Maximum number of retry attempts
            
        Returns:
            str: LLM response
            
        Raises:
            Exception: If all retries fail
        """
        for attempt in range(max_retries):
            try:
                completion = self.client.chat.completions.create(
                    model="nvidia/nvidia-nemotron-nano-9b-v2",
                    messages=[
                        {"role": "system", "content": system_message},
                        {"role": "user", "content": prompt}
                    ],
                    temperature=temperature,
                    top_p=0.95,
                    max_tokens=max_tokens,
                    frequency_penalty=0,
                    presence_penalty=0,
                    stream=True,
                    extra_body={
                        "min_thinking_tokens": 500,
                        "max_thinking_tokens": 2000
                    }
                )

                output = ""
                reasoning_output = ""
                
                for chunk in completion:
                    # Handle reasoning content (thinking process)
                    reasoning = getattr(chunk.choices[0].delta, "reasoning_content", None)
                    if reasoning:
                        reasoning_output += reasoning
                    
                    # Handle main response content
                    if chunk.choices[0].delta.content is not None:
                        output += chunk.choices[0].delta.content

                # Log reasoning in development mode (optional)
                if os.getenv('DEBUG_MODE') == 'true' and reasoning_output:
                    print(f"[LLM Reasoning]: {reasoning_output}")

                return output.strip()

            except Exception as e:
                print(f"Attempt {attempt + 1} failed: {str(e)}")
                if attempt == max_retries - 1:
                    raise Exception(f"Failed to get LLM response after {max_retries} attempts: {str(e)}")
                
                # Wait before retrying (exponential backoff)
                time.sleep(2 ** attempt)
        
        return "Sorry, I'm having trouble processing your request right now."

# Global client instance
_client = None

def get_client() -> NVIDIAClient:
    """Get or create global client instance."""
    global _client
    if _client is None:
        _client = NVIDIAClient()
    return _client

def ask_llm(prompt: str, **kwargs) -> str:
    """
    Convenience function to ask the LLM a question.
    
    Args:
        prompt: The prompt to send to the LLM
        **kwargs: Additional arguments to pass to ask_llm method
        
    Returns:
        str: LLM response
    """
    try:
        client = get_client()
        return client.ask_llm(prompt, **kwargs)
    except Exception as e:
        st.error(f"Error communicating with LLM: {str(e)}")
        return "I apologize, but I'm having trouble processing your request right now. Please try again."

def test_connection() -> bool:
    """
    Test the connection to NVIDIA API.
    
    Returns:
        bool: True if connection is successful, False otherwise
    """
    try:
        client = get_client()
        response = client.ask_llm("Hello, please respond with 'Connection successful!'", max_tokens=100)
        return "successful" in response.lower()
    except Exception as e:
        print(f"Connection test failed: {str(e)}")
        return False

# For backward compatibility, keep the original function signature
def ask_llm_original(prompt: str) -> str:
    """
    Original function signature as specified in requirements.
    This is maintained for backward compatibility.
    """
    return ask_llm(prompt)