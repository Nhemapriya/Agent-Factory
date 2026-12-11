"""classify_severity: the company severity matrix, as code (deterministic, testable)."""

RESPONSE = {"P1": "15 minutes, page the on-call now", "P2": "1 hour", "P3": "next business day", "P4": "3 business days"}


def classify_severity(customer_facing: bool, impact: str, users_affected: int) -> dict:
    """Return the incident severity (P1-P4) from the severity matrix.

    Args:
        customer_facing: True if customers (shoppers) are affected, False if only employees.
        impact: "outage" if the service is down or failing for everyone affected, "degraded" if it is slow or partly working.
        users_affected: Rough number of people affected (1 for a single person).

    Returns:
        A dict with severity, the matrix rule that matched and the response target.
    """
    impact = (impact or "").strip().lower()
    if users_affected <= 1:
        sev, rule = "P4", "Single user affected"
    elif customer_facing and impact == "outage":
        sev, rule = "P1", "Customer-facing service down"
    elif customer_facing:
        sev, rule = "P2", "Customer-facing service degraded"
    elif impact == "outage" and users_affected >= 50:
        sev, rule = "P2", "Internal service down for 50+ employees"
    else:
        sev, rule = "P3", "Internal service degraded, or down for fewer than 50 employees"
    return {"severity": sev, "rule": rule, "respond_within": RESPONSE[sev]}
