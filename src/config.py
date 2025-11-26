import os

from dotenv import load_dotenv

# Load variables from .env if it exists
load_dotenv()

raw_use_gemini = os.getenv("USE_GEMINI", "false")
USE_GEMINI = raw_use_gemini.lower() == "true"

GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
