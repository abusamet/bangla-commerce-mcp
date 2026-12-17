<p align="center">
  <img src="assets/banner.svg" alt="bangla-commerce-mcp — Bangladesh commerce tools for AI agents" width="100%">
</p>

<h1 align="center">bangla-commerce-mcp</h1>

<p align="center">
  A Model Context Protocol (MCP) server that gives AI agents Bangladesh commerce tools:
  Bangla/Banglish order parsing, BD phone validation, delivery zones, missing-field
  questions, and lakh-style BDT formatting.
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-gold.svg" alt="MIT License"></a>
  <a href="https://github.com/abusamet/bangla-commerce-mcp/actions/workflows/ci.yml"><img src="https://github.com/abusamet/bangla-commerce-mcp/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/Python-3.11%2B-blue.svg" alt="Python 3.11+">
  <img src="https://img.shields.io/badge/MCP-stdio-12294d.svg" alt="MCP over stdio">
  <img src="https://img.shields.io/badge/PRs-welcome-brightgreen.svg" alt="PRs welcome">
</p>

## Why this exists

Bangladesh runs on Facebook commerce. Orders arrive as messy Messenger text —
*"apu 2 ta lal saree nibo, COD, mirpur 10, 01712345678"* — mixing Bangla script,
Banglish (Roman Bangla), and English in one line. Generic AI agents guess at
these messages: they misread Bangla digits, invent delivery charges, and ask
for information the customer already gave.

`bangla-commerce-mcp` gives the agent deterministic tools instead. It parses
the message into structured JSON, validates the phone number, classifies the
delivery zone, and returns exactly which fields are still missing — with
ready-to-send follow-up questions in Banglish and Bangla. What it cannot
determine, it leaves absent: **absent means "ask the customer", never guess.**
It never invents a price, stock status, delivery charge, or date.

## Key features

- **5 MCP tools** over stdio (JSON-RPC 2.0): `parse_order_message`,
  `validate_bd_phone`, `delivery_zone`, `missing_order_fields`, `format_bdt`
- **Trilingual parsing** — Bangla script, Banglish, and English in one message;
  Bangla digits (০১৭…) normalized automatically
- **Real BD phone validation** — `01[3-9]` prefixes, `+880` forms, separators,
  operator-by-prefix with a number-portability caveat
- **Delivery zone, not charges** — inside/outside Dhaka from 40 known
  areas/districts or explicit phrases; unknown stays unknown
- **Missing-field questions** in Banglish and Bangla script, so the agent asks
  only what is actually missing
- **Lakh-style BDT formatting** — `120000` → `৳1,20,000` / `৳১,২০,০০০` /
  "1.2 lakh taka"
- **Stdlib-only Python 3.11+**, fully offline, no API keys, no network calls
- **Agent prompts included** — system prompt, automation workflow, and tool
  recipes in [`prompts/`](prompts/)

## Architecture

<p align="center">
  <img src="assets/architecture.svg" alt="Architecture: AI agent → MCP over stdio → Bangladesh commerce tools" width="100%">
</p>

The client (Claude Desktop/Code, Cursor, VS Code, Codex, or your own agent)
spawns `bangla-commerce-mcp` as a subprocess and speaks MCP over stdio:
`initialize` → `notifications/initialized` → `tools/list` → `tools/call`.
Each tool returns both MCP text content (JSON) and `structuredContent`.
Parsing is rule-based and deterministic — the same message always produces
the same structure, which makes agent behaviour auditable.

## Quick start

> Not on PyPI yet — install from GitHub.

```bash
pip install "git+https://github.com/abusamet/bangla-commerce-mcp.git"
bangla-commerce-mcp --list-tools   # sanity check: prints the 5 tool definitions
```

### Claude Desktop

Add to `claude_desktop_config.json` (see
[`examples/claude_desktop_config.json`](examples/claude_desktop_config.json)):

```json
{
  "mcpServers": {
    "bangla-commerce": {
      "command": "bangla-commerce-mcp",
      "args": []
    }
  }
}
```

### Cursor

Add to `.cursor/mcp.json` (see
[`examples/cursor_mcp.json`](examples/cursor_mcp.json)):

```json
{
  "mcpServers": {
    "bangla-commerce": {
      "command": "bangla-commerce-mcp",
      "args": []
    }
  }
}
```

### Try it without a client

```bash
git clone https://github.com/abusamet/bangla-commerce-mcp.git
cd bangla-commerce-mcp
python examples/demo_client.py
```

The demo client spawns the server, performs the MCP handshake, lists tools,
and calls three of them with fictional sample data.

## Tools

| Tool | Input | Returns |
| --- | --- | --- |
| `parse_order_message` | `{text}` | Structured order: name hint, phone, quantity, colours, sizes, payment method, delivery zone, areas, BDT amount, address hint, completeness score, missing fields |
| `validate_bd_phone` | `{phone}` | `valid`, normalized `+880…` form, national form, prefix, operator by prefix (MNP caveat included) |
| `delivery_zone` | `{area_or_address}` | `inside_dhaka` / `outside_dhaka` / `unknown`, matched area, basis — never a charge |
| `missing_order_fields` | `{text}` | Missing fields, completeness score, next questions in Banglish + Bangla |
| `format_bdt` | `{amount, bangla_digits?}` | `৳1,20,000`, optional Bangla digits, short scale words ("1.2 lakh taka") |

Example — `parse_order_message` on
`"Apu amar nam Rahim Uddin, 2 ta lal panjabi size XL nibo, cash on delivery, thikana: house 5 road 2 Mirpur 10, phone 01712345678, dam 850 tk"`
(fictional sample number):

```json
{
  "name": "Rahim Uddin",
  "phone": "+8801712345678",
  "phone_national": "01712345678",
  "quantity": 2,
  "colours": ["red"],
  "sizes": ["XL"],
  "payment_method": "cash_on_delivery",
  "delivery_zone": "inside_dhaka",
  "areas": ["Mirpur"],
  "amount_bdt": 850,
  "address_hint": "house 5 road 2 Mirpur 10",
  "completeness_score": 100,
  "missing_fields": [],
  "ready_for_human_confirmation": true
}
```

And `missing_order_fields` on `"apu 1 ta golapi saree nibo"` reports
`missing_fields: ["phone", "name", "address", "payment_method"]` with a
completeness score of 30 and bilingual questions for exactly those fields.

## Agentic prompts & automation

The [`prompts/`](prompts/) directory ships ready-to-use agent material:

- [`prompts/system_agent.md`](prompts/system_agent.md) — system prompt for an
  F-commerce page-admin agent using these tools, with hard rules: human
  approval before confirming any order, never invent price/stock/charge/date,
  never ask for payment secrets in chat.
- [`prompts/automation_workflow.md`](prompts/automation_workflow.md) —
  Messenger → parse → fill gaps → validate → human confirmation → sheet/CRM
  pipeline for n8n/Make/Zapier-style automation.
- [`prompts/tool_recipes.md`](prompts/tool_recipes.md) — five worked agent
  workflows: inbox-to-order-row, phone-list cleaning, zone splitting,
  BDT quoting, and a daily order digest.

## Limitations

- Rule-based lexicon: unseen spellings, colours, or areas will not match —
  they surface as missing fields for a human/agent to ask about, by design.
- Name and address extraction are pattern hints, not guarantees; always show
  the summary back to the customer.
- One quantity per message; multi-item orders need per-item splitting upstream.
- Operator names are original prefix allocations; ported numbers may now be
  on a different network.
- Zone classification follows common Dhaka delivery practice, not courier
  policy — apply your own charge table after classification.

## Roadmap

- More areas/districts and spelling variants from real (anonymized) messages
- Multi-item order splitting
- Optional HTTP transport for hosted deployments
- PyPI release once the tool surface stabilizes

## Contributing

Issues and PRs are welcome — especially new Bangla/Banglish spelling variants
with a failing test case. See [CONTRIBUTING.md](CONTRIBUTING.md). Please use
fictional phone numbers in examples and tests.

## License

[MIT](LICENSE) © 2026 Abu Samet Ibna Haque
