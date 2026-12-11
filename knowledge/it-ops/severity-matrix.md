# Lumora Retail: Incident Severity Matrix

Owner: Site Reliability Engineering (SRE). Applies to every production and internal service.

## How to pick a severity

| Severity | When | Respond within |
|---|---|---|
| P1 | A customer-facing service is down (an outage for shoppers: checkout, payments, login, the app or website) | 15 minutes, page the on-call now |
| P2 | A customer-facing service is degraded (slow, delayed or partly failing), or an internal service is down for 50 or more employees | 1 hour |
| P3 | An internal service is degraded, or down for fewer than 50 employees | Next business day |
| P4 | A single user is affected, or a cosmetic issue or a request | 3 business days |

## Rules of thumb

- If only one person is affected, it is P4, even if they are a VIP.
- "Customer-facing" means shoppers on the Lumora app or website. Employee-only tools are internal.
- If you are unsure between two levels, pick the higher one and say why. The incident commander can downgrade later.
- Every P1 and P2 needs an incident channel named #inc-<date>-<service>.
