from tools.google_sheets_tool import get_tasks_from_sheet
from tools.slack_tool import get_recent_slack_messages
from agents.planner_agent import generate_daily_plan
from memory.session_memory import load_last_plan, save_plan, diff_plans
from logger import logger


def run_daily_planning():
    """
    Orchestrates the daily planning flow:
    - Fetch tasks from Google Sheets (mock)
    - Fetch Slack messages (mock)
    - Optionally compare with previous plan (memory)
    - Pass them to the planner agent
    - Save the new plan
    - Return the prioritized plan
    """
    tasks = get_tasks_from_sheet()
    slack_messages = get_recent_slack_messages()

    previous = load_last_plan()

    plan = generate_daily_plan(tasks, slack_messages)

    # Compare with previous plan if we have one
    if previous is None:
        logger.info("No previous plan found. This is the first saved plan.")
    else:
        prev_created_at = previous.get("created_at")
        prev_plan = previous.get("plan", [])
        changes = diff_plans(prev_plan, plan)

        logger.info(f"Comparing plan to previous run from {prev_created_at}.")

        if (
            changes["priority_changes"]
            or changes["new_tasks"]
            or changes["removed_tasks"]
        ):
            logger.info(f"Plan changes since last run: {changes}")
        else:
            logger.info("No changes compared to the last saved plan.")

    # Save the new plan to disk as the latest memory
    save_plan(plan)

    return plan
