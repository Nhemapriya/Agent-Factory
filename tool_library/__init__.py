"""The approved tool library.

The factory may only give a new agent tools from this catalog. It never writes new tool code.
Each entry names the module that is copied (vendored) into the generated agent, so every
generated agent deploys on its own.
"""

CATALOG = {
    "search_docs": {
        "module": "docs",
        "description": "Search the agent's knowledge collection in Cloud Storage and return the best "
                       "matching sections with their source document and heading (for citations).",
        "needs_collection": True,
    },
    "classify_severity": {
        "module": "severity",
        "description": "Deterministic incident severity (P1-P4) from the company severity matrix, "
                       "given customer_facing, impact (outage|degraded) and users_affected.",
        "needs_collection": False,
    },
    "calculate": {
        "module": "calc",
        "description": "Safely evaluate an arithmetic expression, e.g. '3 * 800' or '6000 - 5000'.",
        "needs_collection": False,
    },
    "get_current_date": {
        "module": "clock",
        "description": "Today's date and weekday in India Standard Time.",
        "needs_collection": False,
    },
}

# Knowledge collections that exist under gs://<bucket>/knowledge/<collection>/
COLLECTIONS = {
    "it-ops": "IT operations: the incident severity matrix and service runbooks (owning team, on-call, first steps).",
    "finance": "Finance: the travel and expense policy (limits, approvals, what is not reimbursable).",
}
