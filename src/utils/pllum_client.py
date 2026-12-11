import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# Load environment variables
load_dotenv()

class PLLuMClient:
    def __init__(self, temperature=1, max_tokens=500):
        self.api_key = os.getenv("PLLUM_API_KEY")
        self.base_url = os.getenv("PLLUM_BASE_URL")
        self.model_name = os.getenv("PLLUM_MODEL_NAME") or "CYFRAGOVPL/pllum-12b-nc-chat-250715"
        self.temperature = temperature
        # Further reduce max_tokens for completion to leave room for input.
        # Context window is 4096. If input is ~3500, completion can be at most ~500.
        self.max_tokens = max_tokens
        
        if not self.api_key or self.api_key == "your_api_key_here":
            raise ValueError("PLLUM_API_KEY is not set in .env file.")
        if not self.base_url:
            raise ValueError("PLLUM_BASE_URL is not set in .env file.")

    def get_llm(self):
        return ChatOpenAI(
            model=self.model_name,
            openai_api_key="EMPTY",  # The PLLuM API expects "EMPTY" or a dummy value here if using custom headers
            openai_api_base=self.base_url,
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            default_headers={
                'Ocp-Apim-Subscription-Key': self.api_key
            }
        )

# Simple test if executed directly
if __name__ == "__main__":
    try:
        client = PLLuMClient()
        llm = client.get_llm()
        print(f"Initialized PLLuM client for model: {client.model_name}")
        # We don't invoke it here to avoid cost/errors if API key is invalid in dev, 
        # but in a real scenario we could do a simple hello world.
    except Exception as e:
        print(f"Error initializing client: {e}")

