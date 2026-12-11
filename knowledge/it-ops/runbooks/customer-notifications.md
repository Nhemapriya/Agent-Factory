# Runbook: Customer Notifications (email, SMS, push)

Owning team: Customer Messaging. On-call: #messaging-oncall.
Customer-facing: yes. Services: notification-service, email-relay, sms-gateway.

## Symptoms
- Order confirmation, shipping or OTP emails and SMS are delayed or not delivered.
- The notification queue depth keeps growing.

## First steps
1. Check the notification-service queue depth and the email-relay error logs.
2. If the email provider is throttling, switch to the secondary provider.
3. OTP SMS delays block login: treat them as login-impacting and check sms-gateway first.
4. Tell Customer Support so they can answer "where is my email" tickets.

## Escalation
Customer Messaging lead, then SRE.
