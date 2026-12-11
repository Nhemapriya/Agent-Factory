# Runbook: Checkout and Payments

Owning team: Payments & Checkout. On-call: #payments-oncall (PagerDuty service "checkout-api").
Customer-facing: yes. Services: checkout-api, payment-gateway-router, order-service.

## Symptoms
- Shoppers see "Something went wrong" at checkout, HTTP 500 or 502 errors from checkout-api.
- Payment success rate drops below 95%, or UPI or card payments fail.

## First steps
1. Page #payments-oncall and open an incident channel.
2. Check the checkout-api error-rate dashboard and the last deployment. If a deploy went out in the last hour, roll it back.
3. Check payment-gateway-router: if one gateway is failing, fail over UPI and cards to the backup gateway.
4. Post a customer status update within 30 minutes for any P1.

## Escalation
Payments engineering manager, then the VP Engineering if not mitigated in 60 minutes.
