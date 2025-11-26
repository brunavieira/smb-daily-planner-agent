"""
Session memory management for the agent.
"""
import json
import os
from datetime import datetime
from typing import List, Dict, Optional

# Project root = folder above src
PROJECT_ROOT = os.path.dirname(os.path.dirname(__file__))

# Directory where we'll store memory files
MEMORY_DIR = os.path.join(PROJECT_ROOT, "memory_data")
os.makedirs(MEMORY_DIR, exist_ok=True)

LAST_PLAN_PATH = os.path.join(MEMORY_DIR, "last_plan.json")


def save_plan(plan: List[Dict]) -> None:
    """
    Save the latest daily plan to disk, along with a timestamp.

    plan: list of {"task": str, "priority": int}
    """
    payload = {
        "created_at": datetime.utcnow().isoformat() + "Z",
        "plan": plan,
    }

    with open(LAST_PLAN_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)


def load_last_plan() -> Optional[Dict]:
    """
    Load the last saved plan from disk.

    Returns:
      {
        "created_at": <ISO timestamp>,
        "plan": [ {"task": ..., "priority": ...}, ... ]
      }
    or None if no previous plan exists.
    """
    if not os.path.exists(LAST_PLAN_PATH):
        return None

    try:
        with open(LAST_PLAN_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data
    except (json.JSONDecodeError, OSError):
        # If file is corrupted or unreadable, act as if there is no memory
        return None


def diff_plans(old_plan: List[Dict], new_plan: List[Dict]) -> Dict:
    """
    Compare two plans and return a simple diff:

    {
      "priority_changes": [
        {"task": str, "old_priority": int, "new_priority": int},
        ...
      ],
      "new_tasks": [str, ...],
      "removed_tasks": [str, ...]
    }
    """
    # Map tasks to priorities for quick lookup
    old_map = {item["task"]: item["priority"] for item in old_plan}
    new_map = {item["task"]: item["priority"] for item in new_plan}

    priority_changes = []
    new_tasks = []
    removed_tasks = []

    # Check for changed or removed tasks
    for task, old_priority in old_map.items():
        if task not in new_map:
            removed_tasks.append(task)
        else:
            new_priority = new_map[task]
            if new_priority != old_priority:
                priority_changes.append(
                    {
                        "task": task,
                        "old_priority": old_priority,
                        "new_priority": new_priority,
                    }
                )

    # Check for newly added tasks
    for task in new_map.keys():
        if task not in old_map:
            new_tasks.append(task)

    return {
        "priority_changes": priority_changes,
        "new_tasks": new_tasks,
        "removed_tasks": removed_tasks,
    }
