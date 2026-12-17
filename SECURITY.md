# Security Policy

## Scope

`bangla-commerce-mcp` is a local stdio server. It makes no network calls,
reads no credentials, and stores nothing. The main risks are therefore in
how a host agent uses its output.

## Safe-use guidance

- Treat parsed fields as hints. Confirm orders with the customer and a
  human admin before dispatch or payment.
- Never ask customers for payment secrets (bKash/Nagad PIN, OTP, card
  numbers) in chat; this server never needs them.
- Do not expose the stdio server directly to untrusted network clients.
  If you wrap it in HTTP, add your own authentication and rate limiting.
- Keep customer messages and parsed orders in your own systems under your
  own privacy obligations; this project does not collect them.

## Reporting a vulnerability

Please open a GitHub issue with the label `security` describing the problem
and a minimal reproduction using fictional data. Do not include real
customer information in reports.
