import logging
from logging.handlers import RotatingFileHandler
import os

# Ensure a logs directory exists
LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
os.makedirs(LOG_DIR, exist_ok=True)

LOG_FILE_PATH = os.path.join(LOG_DIR, "agent.log")

# Create a logger
logger = logging.getLogger("smb_daily_planner")
logger.setLevel(logging.INFO)  # You can change to DEBUG if you want more detail

# Formatter: how each log line will look
formatter = logging.Formatter(
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# File handler (rotating log file)
file_handler = RotatingFileHandler(
    LOG_FILE_PATH, maxBytes=500_000, backupCount=3
)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# Console handler (still see logs in terminal)
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)
