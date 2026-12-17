# SPDX-License-Identifier: MIT
"""MCP tool definitions and dispatch for bangla-commerce-mcp."""

from __future__ import annotations

import json
from typing import Any, Callable

from . import commerce

ToolFn = Callable[[dict[str, Any]], dict[str, Any]]


def _require_str(args: dict[str, Any], key: str) -> str:
    value = args.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{key}' must be a non-empty string")
    return value


def _parse_order_message(args: dict[str, Any]) -> dict[str, Any]:
    return commerce.parse_order_message(_require_str(args, "text"))


def _validate_bd_phone(args: dict[str, Any]) -> dict[str, Any]:
    return commerce.validate_bd_phone(_require_str(args, "phone"))


def _delivery_zone(args: dict[str, Any]) -> dict[str, Any]:
    return commerce.delivery_zone(_require_str(args, "area_or_address"))


def _missing_order_fields(args: dict[str, Any]) -> dict[str, Any]:
    return commerce.missing_order_fields(_require_str(args, "text"))


def _format_bdt(args: dict[str, Any]) -> dict[str, Any]:
    if "amount" not in args:
        raise ValueError("'amount' is required")
    bangla = args.get("bangla_digits", False)
    if not isinstance(bangla, bool):
        raise ValueError("'bangla_digits' must be a boolean")
    return commerce.format_bdt(args["amount"], bangla_digits=bangla)


TOOLS: list[dict[str, Any]] = [
    {
        "name": "parse_order_message",
        "description": (
            "Parse a Bangla, Banglish (Roman Bangla), or English "
            "Facebook-commerce order message into structured JSON: customer "
            "name hint, validated BD mobile, quantity, colours, sizes, "
            "payment method (COD/bKash/Nagad/Rocket/bank/card), delivery "
            "zone (inside/outside Dhaka), known areas/districts, BDT amount, "
            "address hints, completeness score, and missing fields. "
            "Rule-based; absent fields mean 'ask the customer', never guess."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string",
                         "description": "Raw customer order message."}
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "validate_bd_phone",
        "description": (
            "Validate a Bangladeshi mobile number (01[3-9] + 8 digits, "
            "+880 forms, spaces/dashes, Bangla digits). Returns normalized "
            "+880 form and the operator by original prefix allocation — "
            "with mobile number portability the current operator may differ."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "phone": {"type": "string",
                          "description": "Phone number to validate."}
            },
            "required": ["phone"],
            "additionalProperties": False,
        },
    },
    {
        "name": "delivery_zone",
        "description": (
            "Classify an area or address as inside_dhaka, outside_dhaka, or "
            "unknown, with the matched known area/district. Zone only — "
            "this tool never invents a delivery charge."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "area_or_address": {
                    "type": "string",
                    "description": "Area name or address text.",
                }
            },
            "required": ["area_or_address"],
            "additionalProperties": False,
        },
    },
    {
        "name": "missing_order_fields",
        "description": (
            "Given a raw order message, return which required fields are "
            "missing (phone, name, quantity, colour_or_size, address, "
            "payment_method), a completeness score, and ready-to-send "
            "follow-up questions in Banglish and Bangla script."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string",
                         "description": "Raw customer order message."}
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "format_bdt",
        "description": (
            "Format a Bangladeshi taka amount with lakh-style digit "
            "grouping (120000 -> ৳1,20,000), optional Bangla digits, and a "
            "short scale rendering (120000 -> '1.2 lakh taka')."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "amount": {"type": "number",
                           "description": "Amount in BDT, not negative."},
                "bangla_digits": {
                    "type": "boolean",
                    "description": "Render digits in Bangla script.",
                    "default": False,
                },
            },
            "required": ["amount"],
            "additionalProperties": False,
        },
    },
]

_DISPATCH: dict[str, ToolFn] = {
    "parse_order_message": _parse_order_message,
    "validate_bd_phone": _validate_bd_phone,
    "delivery_zone": _delivery_zone,
    "missing_order_fields": _missing_order_fields,
    "format_bdt": _format_bdt,
}


def list_tools() -> list[dict[str, Any]]:
    """Return the MCP tool definitions."""
    return TOOLS


def call_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Run one tool and wrap the result in MCP content form.

    Raises KeyError for an unknown tool name; tool-level failures are
    returned with ``isError: true`` instead of raising.
    """
    fn = _DISPATCH.get(name)
    if fn is None:
        raise KeyError(name)
    try:
        result = fn(arguments)
    except (ValueError, TypeError) as exc:
        return {
            "content": [{"type": "text", "text": f"Error: {exc}"}],
            "isError": True,
        }
    return {
        "content": [
            {"type": "text",
             "text": json.dumps(result, ensure_ascii=False, indent=2)}
        ],
        "structuredContent": result,
        "isError": False,
    }
