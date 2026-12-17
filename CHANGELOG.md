# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions follow
[Semantic Versioning](https://semver.org/).

## [0.1.0] - 2026-12-18

### Added

- MCP server over stdio (JSON-RPC 2.0): `initialize`, `ping`, `tools/list`,
  `tools/call`, with standard error codes for unknown methods and bad params.
- `parse_order_message` — Bangla/Banglish/English F-commerce order parsing
  into structured JSON with completeness score and missing fields.
- `validate_bd_phone` — BD mobile validation, +880 normalization, operator
  by prefix with number-portability caveat.
- `delivery_zone` — inside/outside Dhaka classification for 40 known
  areas/districts; never invents a delivery charge.
- `missing_order_fields` — bilingual (Banglish + Bangla) follow-up questions.
- `format_bdt` — lakh-style grouping, Bangla digits, lakh/crore scale words.
- Agent prompts (`prompts/`), client config examples and demo client
  (`examples/`), banner/architecture assets, CI on Python 3.11–3.13.
