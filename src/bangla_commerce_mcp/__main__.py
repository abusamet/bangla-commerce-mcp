# SPDX-License-Identifier: MIT
"""Allow ``python -m bangla_commerce_mcp`` to run the stdio server."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
