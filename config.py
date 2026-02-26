import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
AIRLINE_API_BASE_URL: str = os.getenv("AIRLINE_API_BASE_URL", "https://api.your-airline.com/v1")
AIRLINE_API_KEY: str = os.getenv("AIRLINE_API_KEY", "")
MODEL: str = "gpt-4o"
