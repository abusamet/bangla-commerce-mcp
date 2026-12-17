# Contributing

Thanks for helping make Bangladesh commerce tooling better for AI agents.

## Ground rules

- **Fictional data only.** Sample phone numbers must be obviously fictional
  (e.g. `01712345678`). Never commit a real customer's name, number, or address.
- **No invented facts.** Tools must never fabricate prices, delivery charges,
  stock, or dates. Absent data stays absent so agents ask instead of guessing.
- **Stdlib only.** The server must keep running anywhere Python 3.11+ runs,
  with no network calls and no API keys.

## Adding a spelling variant or area

1. Add a failing test in `tests/` with the exact message that misparses.
2. Extend the lexicon in `src/bangla_commerce_mcp/commerce.py`.
3. Run the suite:

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
python -m compileall -q src tests examples
```

## Pull requests

- Keep changes focused; one lexicon/tool change per PR where possible.
- Update `CHANGELOG.md` under an "Unreleased" heading.
- CI must pass on Python 3.11, 3.12, and 3.13.
