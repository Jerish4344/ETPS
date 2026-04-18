"""
Keyword-based NLP classifier for auto-classifying challenges into themes.

Rules are defined as (theme_name, keyword_list) pairs. The classifier scans
challenge text for keyword hits and assigns the theme with the most matches.
Falls back to 'General Issue' when no keywords match.
"""
import re
from typing import Optional

# Theme → keywords mapping.  Order matters only for tie-breaking (first wins).
THEME_RULES: list[tuple[str, list[str]]] = [
    (
        "System Issue",
        [
            "sap", "system", "software", "erp", "server", "downtime",
            "login", "access", "bug", "crash", "network", "slow",
            "application", "technology", "it support", "hardware",
            "computer", "laptop", "database", "integration",
        ],
    ),
    (
        "People Issue",
        [
            "people", "team", "accountability", "manpower", "hiring",
            "retention", "training", "skill", "attrition", "culture",
            "motivation", "communication", "conflict", "leadership",
            "absenteeism", "workforce", "staffing", "morale",
        ],
    ),
    (
        "Process Issue",
        [
            "process", "workflow", "sop", "procedure", "approval",
            "bottleneck", "delay", "compliance", "policy", "manual",
            "redundant", "inefficient", "bureaucracy", "paperwork",
            "standardization", "automation", "turnaround",
        ],
    ),
    (
        "Resource Issue",
        [
            "budget", "resource", "fund", "cost", "expense", "inventory",
            "supply", "shortage", "equipment", "infrastructure",
            "capacity", "space", "material",
        ],
    ),
    (
        "Customer Issue",
        [
            "customer", "client", "complaint", "feedback", "service",
            "satisfaction", "return", "refund", "delivery", "experience",
        ],
    ),
    (
        "Communication Issue",
        [
            "communication", "email", "update", "clarity", "transparency",
            "information", "reporting", "escalation", "alignment",
            "silos", "coordination",
        ],
    ),
]


def classify_challenge(text: str) -> str:
    """
    Classify a challenge description into a theme.

    Returns the theme name with the highest keyword hit count.
    Ties are broken by rule order (first defined wins).
    Returns 'General Issue' if no keywords match.
    """
    if not text:
        return "General Issue"

    text_lower = text.lower()
    best_theme: Optional[str] = None
    best_score = 0

    for theme_name, keywords in THEME_RULES:
        score = sum(
            1 for kw in keywords if re.search(r"\b" + re.escape(kw) + r"\b", text_lower)
        )
        if score > best_score:
            best_score = score
            best_theme = theme_name

    return best_theme if best_theme else "General Issue"


def get_all_theme_names() -> list[str]:
    """Return the list of all possible theme names (including General Issue)."""
    return [t[0] for t in THEME_RULES] + ["General Issue"]
