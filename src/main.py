"""
Main entry point for the SMB Daily Planner Agent.
"""
from agents.orchestrator import run_daily_planning
from config import USE_GEMINI
from logger import logger


def main():
    logger.info("Starting SMB Daily Planner Agent.")
    logger.info(f"Gemini mode: {'ON' if USE_GEMINI else 'OFF'}")

    plan = run_daily_planning()

    logger.info("Generated daily plan:")
    print("\n=== Suggested Daily Plan ===")
    for i, item in enumerate(plan, start=1):
        task = item["task"]
        priority = item["priority"]
        print(f"{i}. {task} (priority: {priority})")


if __name__ == "__main__":
    main()

