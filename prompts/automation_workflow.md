# Automation Workflow — Messenger to Confirmed Order

A reference pipeline for wiring `bangla-commerce-mcp` into a page-admin
automation (n8n, Make, Zapier, or your own service). The MCP server itself
is transport-only: it parses and validates, it does not send messages.

## Pipeline

1. **Intake** — A new Messenger/WhatsApp message arrives at your webhook.
   Keep the raw text and sender id; never edit the customer's words.
2. **Parse** — Call `parse_order_message`. Store the structured result
   against the conversation.
3. **Complete the gaps** — If `missing_fields` is non-empty, call
   `missing_order_fields` and send the `next_questions` for the missing
   fields only, in the customer's script. Merge answers into the stored
   order and re-parse the combined text.
4. **Validate** — Run `validate_bd_phone` on the collected number and
   `delivery_zone` on the address. Unknown zone or invalid phone goes to
   a human, not to a guess.
5. **Human confirmation** — When `ready_for_human_confirmation` is true,
   push a summary card to the admin (sheet/CRM/Telegram): name, phone,
   item, quantity, colour/size, address, zone, payment method, amount if
   the customer stated one. The admin approves, edits, or rejects.
6. **Bookkeeping** — On approval, write the order to your sheet/CRM with
   the raw message attached for audit. Format amounts with `format_bdt`.
7. **Customer update** — Only after human approval, message the customer
   the confirmed summary. Delivery charge and date come from the shop's
   own confirmed figures — never from the parser.

## Guardrails

- No auto-confirmation: step 5 is a human gate, always.
- No invented price/stock/charge/date at any step.
- Log parse results with the raw message so mistakes are auditable and
  lexicon gaps can become issues/PRs.
- Sample/fictional numbers in tests and demos must never be messaged.
