# sequential_trip_agent/agent.py
from __future__ import annotations
from typing import Dict, Literal
from dataclasses import dataclass

from google.adk.agents import LlmAgent, SequentialAgent

# =========================
# Model to use with ADK
# =========================
# Use a regular text model; you can change this to a Live model if you want voice later.
GEMINI_MODEL = "gemini-2.0-flash"  # e.g., "gemini-2.0-flash", "gemini-2.0-pro"

# =========================
# Simple cost-estimation tool
# =========================

@dataclass
class CostInputs:
    destination: str
    days: int
    style: Literal["budget", "standard", "luxury"] = "standard"
    travelers: int = 1

def _style_multipliers(style: str) -> Dict[str, float]:
    style = style.lower()
    if style == "budget":
        return {"lodging": 40, "food": 20, "transport": 10, "activities": 15}
    if style == "luxury":
        return {"lodging": 180, "food": 90, "transport": 35, "activities": 60}
    # default: standard
    return {"lodging": 90, "food": 40, "transport": 20, "activities": 30}

def _destination_adjustment(dest: str) -> float:
    """Tiny heuristic to nudge costs for some common regions."""
    d = dest.lower()
    # You can extend this list as you like; keep it deterministic.
    if any(k in d for k in ["japan", "tokyo", "osaka", "singapore", "switzerland"]):
        return 1.35
    if any(k in d for k in ["usa", "new york", "sf", "san francisco", "canada", "europe"]):
        return 1.2
    if any(k in d for k in ["vietnam", "thailand", "india", "nepal", "bali", "indonesia"]):
        return 0.85
    return 1.0

def estimate_cost(
    destination: str,
    days: int,
    style: str = "standard",
    travelers: int = 1,
) -> dict:
    """
    Estimate trip costs deterministically.
    Returns a dict with status, breakdown (per-day & total), and total_usd.
    """
    if days <= 0 or travelers <= 0 or not destination.strip():
        return {
            "status": "error",
            "error_message": "Provide a valid destination, positive days, and positive travelers.",
        }

    base = _style_multipliers(style)
    adj = _destination_adjustment(destination)

    per_day = {
        "lodging_usd": round(base["lodging"] * adj * travelers, 2),
        "food_usd": round(base["food"] * adj * travelers, 2),
        "transport_local_usd": round(base["transport"] * adj * travelers, 2),
        "activities_usd": round(base["activities"] * adj * travelers, 2),
    }
    per_day_total = sum(per_day.values())

    total = round(per_day_total * days, 2)
    breakdown = {
        "per_day_usd": per_day,
        "per_day_total_usd": round(per_day_total, 2),
        "days": days,
        "travelers": travelers,
        "style": style,
        "destination": destination,
    }

    return {"status": "success", "breakdown": breakdown, "total_usd": total}

# =========================
# LLM sub-agents
# =========================

# 1) OutlineAgent — produces a structured outline from a free-form trip request.
outline_agent = LlmAgent(
    name="OutlineAgent",
    model=GEMINI_MODEL,
    description="Extracts a structured trip outline from the user's free-form request.",
    instruction=(
        "You are a travel requirements parser.\n"
        "From the user's message, produce a compact JSON object with keys:\n"
        "destination (string), start_date (YYYY-MM-DD or 'unspecified'), days (int),\n"
        "travelers (int), style ('budget'|'standard'|'luxury'), notes (string).\n"
        "If unclear, make sensible assumptions. Output ONLY the JSON."
    ),
    output_key="trip_outline"  # saved to state['trip_outline']
)

# 2) BudgeterAgent — calls the cost tool using the outline.
budgeter_agent = LlmAgent(
    name="BudgeterAgent",
    model=GEMINI_MODEL,
    description="Estimates costs by calling the estimate_cost tool using trip_outline.",
    instruction=(
        "You are a cost-orchestration agent.\n"
        "Read this JSON outline and call the tool with matching arguments:\n"
        "{trip_outline}\n"
        "If 'style' is missing, use 'standard'. Reply ONLY with the tool result JSON."
    ),
    tools=[estimate_cost],           # attaches our deterministic tool
    output_key="cost_result"         # saved to state['cost_result']
)

# 3) FinalizerAgent — generates the final human-readable plan using state.
finalizer_agent = LlmAgent(
    name="FinalizerAgent",
    model=GEMINI_MODEL,
    description="Creates a neat plan + packing list using the outline and cost result.",
    instruction=(
        "You are a trip designer.\n"
        "Use the trip outline and the cost result to craft a friendly, concise output.\n\n"
        "Trip Outline JSON:\n{trip_outline}\n\n"
        "Cost Result JSON:\n{cost_result}\n\n"
        "Respond with:\n"
        "1) A 3–6 bullet day-by-day plan (short bullets).\n"
        "2) A categorized packing list (Essentials, Clothing, Tech, Documents, Meds).\n"
        "3) A one-line budget summary like: 'Estimated total: $X for Y days (Z travelers, style)'.\n"
        "Keep it under ~250 words. No extra commentary."
    ),
    output_key="final_plan"          # saved to state['final_plan']
)

# =========================
# Orchestration — SequentialAgent
# =========================

trip_pipeline = SequentialAgent(
    name="TripPipeline",
    description="Runs Outline -> Budget -> Finalizer in strict order.",
    sub_agents=[outline_agent, budgeter_agent, finalizer_agent],
)

# IMPORTANT: ADK web looks for a top-level variable named `root_agent`.
root_agent = trip_pipeline
