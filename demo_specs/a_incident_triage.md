Request from: SRE team
Agent name: incident_triage

We want an incident triage agent for our on-call engineers. When someone pastes a short
incident description, it should:
- decide the severity (P1 to P4) using our severity matrix, not gut feeling,
- name the owning team and their on-call channel from our runbooks,
- list the first 2 or 3 steps from that team's runbook.
Keep the answer short: severity, why, owning team, first steps. Use our IT ops runbooks.

Examples of what good looks like:
- "Checkout API returning HTTP 500s for all shoppers for the last 20 minutes" -> P1, Payments & Checkout (#payments-oncall); first steps: page on-call, check the last deploy and roll back, check the payment gateway.
- "Order confirmation emails to customers are delayed by about 30 minutes, orders still go through" -> P2, Customer Messaging (#messaging-oncall); check the notification queue and email relay, switch provider if throttled.
- "The internal wiki is slow for some employees in the Chennai office, pages still load" -> P3, Internal Tools (#internal-tools-help).
- "One employee cannot connect to the VPN from home" -> P4, IT Service Desk (#it-helpdesk); raise a ticket, check the SSO account is not locked.
