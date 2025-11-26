"""
Planner agent.

Two modes:
- Heuristic mode (no LLM): simple rules to prioritize tasks.
- Gemini mode (LLM): sends tasks + Slack messages to Gemini and
  expects a JSON plan back.

If Gemini is unavailable or misconfigured, the agent automatically
falls back to heuristic mode so the app always works.
"""

from typing import List, Dict
from config import USE_GEMINI, GEMINI_MODEL, GEMINI_API_KEY
from logger import logger


# Try to import the Gemini SDK.
try:
    from google import genai
except ImportError:
    genai = None


def generate_daily_plan(tasks: List[str], slack_messages: List[str]) -> List[Dict]:
    """
    Public entry point.

    - If USE_GEMINI=true AND Gemini is available: use the LLM.
    - Otherwise: fall back to heuristic implementation.
    """
    if USE_GEMINI:
        if genai is None:
            logger.warning("USE_GEMINI=true but google-genai is not installed. Falling back to heuristic.")
        elif not GEMINI_API_KEY:
            logger.warning("USE_GEMINI=true but GEMINI_API_KEY is missing. Falling back to heuristic.")
        else:
            try:
                return _generate_daily_plan_with_gemini(tasks, slack_messages)
            except Exception as e:
                logger.error(f"Gemini call failed ({e}). Falling back to heuristic.")


    # Default: heuristic mode
    return _generate_daily_plan_heuristic(tasks, slack_messages)


# ----------------------------------------------------------------------
#  HEURISTIC IMPLEMENTATION (fallback & current default)
# ----------------------------------------------------------------------

def _generate_daily_plan_heuristic(tasks: List[str], slack_messages: List[str]) -> List[Dict]:
    """
    Simple rule-based prioritization.
    """

    plan: List[Dict] = []

    slack_text = " ".join(slack_messages).lower()

    for task in tasks:
        priority = 3  # low by default

        task_lower = task.lower()

        # Slightly smarter rules (you can tweak these later)
        if "follow up" in task_lower or "client" in task_lower:
            priority = 2

        # If Slack suggests urgency, bump priority
        if any(keyword in slack_text for keyword in ["follow up", "renewal", "review", "promotion"]):
            if any(word in slack_text for word in task_lower.split()):
                priority = 1

        plan.append({"task": task, "priority": priority})

    plan.sort(key=lambda item: item["priority"])
    return plan


# ----------------------------------------------------------------------
#  GEMINI IMPLEMENTATION (LLM mode)
# ----------------------------------------------------------------------

def _generate_daily_plan_with_gemini(tasks: List[str], slack_messages: List[str]) -> List[Dict]:
    """
    Use Gemini to generate a prioritized daily plan.

    We send:
      - the list of tasks
      - the recent Slack messages

    We ask Gemini to return a JSON list of objects:
      [{"task": "...", "priority": 1}, ...]
    """

    if genai is None:
        raise RuntimeError("google-genai is not installed")

    # Create the Gemini client
    client = genai.Client(api_key=GEMINI_API_KEY)

    # Prepare prompt text
    tasks_text = "\n".join(f"- {t}" for t in tasks)
    slack_text = "\n".join(f"- {m}" for m in slack_messages)

    prompt = f"""
You are an AI assistant helping a small business owner plan their day.

The owner has the following tasks (from their task tracker):

{tasks_text}

Recent Slack messages that may contain action items:

{slack_text}

Your job:
1. Decide which tasks are most important/urgent for TODAY.
2. Assign each task a priority:
   - 1 = high (must do today)
   - 2 = medium (should do today if possible)
   - 3 = low (can be deferred)

Return ONLY valid JSON, with no explanation, no markdown, and no backticks, in this exact format:

[
  {{"task": "task text", "priority": 1}},
  {{"task": "another task", "priority": 2}}
]

Do not include any other text before or after the JSON.
"""

    # Call Gemini to generate the plan
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
    )

    raw_text = response.text.strip()

    import json
    import re

    # 1) First, try to parse the entire response as JSON
    try:
        data = json.loads(raw_text)
    except json.JSONDecodeError:
        # 2) If that fails, try to extract the first JSON array from the text
        match = re.search(r"\[.*\]", raw_text, re.DOTALL)
        if not match:
            logger.warning("[Planner] Gemini returned no JSON array. Falling back to heuristic.")
            return _generate_daily_plan_heuristic(tasks, slack_messages)

        json_str = match.group(0)
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError:
            logger.warning("[Planner] Gemini returned invalid JSON array. Falling back to heuristic.")
            return _generate_daily_plan_heuristic(tasks, slack_messages)

    # At this point, data should be a list of {"task": ..., "priority": ...}
    if not isinstance(data, list):
        logger.warning("[Planner] Gemini JSON was not a list. Falling back to heuristic.")
        return _generate_daily_plan_heuristic(tasks, slack_messages)

    plan: List[Dict] = []
    for item in data:
        if not isinstance(item, dict):
            continue

        task = item.get("task")
        if not task:
            continue

        priority = item.get("priority", 3)

        # Try to coerce priority to an int between 1 and 3
        try:
            priority = int(priority)
        except (TypeError, ValueError):
            priority = 3

        if priority < 1 or priority > 3:
            priority = 3

        plan.append({"task": task, "priority": priority})

    if not plan:
        logger.warning("[Planner] Gemini returned an empty plan. Falling back to heuristic.")
        return _generate_daily_plan_heuristic(tasks, slack_messages)

    plan.sort(key=lambda x: x["priority"])
    return plan
