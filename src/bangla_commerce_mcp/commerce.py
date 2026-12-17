# SPDX-License-Identifier: MIT
"""Bangladesh commerce parsing helpers used by the MCP tools.

Rule-based and dependency-free. The goal is deterministic structure from
messy Bangla, Banglish (Roman Bangla), and English order messages — not
machine-learned inference. Confidence is therefore not claimed; fields are
either matched by an explicit rule or left absent for a human/agent to ask
about.
"""

from __future__ import annotations

import re
from typing import Any

BANGLA_DIGITS = "০১২৩৪৫৬৭৮৯"
_TO_ASCII = str.maketrans(BANGLA_DIGITS, "0123456789")
_TO_BANGLA = str.maketrans("0123456789", BANGLA_DIGITS)

OPERATORS: dict[str, str] = {
    "013": "Grameenphone",
    "017": "Grameenphone",
    "014": "Banglalink",
    "019": "Banglalink",
    "015": "Teletalk",
    "016": "Robi/Airtel",
    "018": "Robi/Airtel",
}

COLOURS: dict[str, tuple[str, ...]] = {
    "red": ("lal", "red", "লাল"),
    "blue": ("nil", "blue", "নীল"),
    "sky_blue": ("akashi", "sky blue", "আকাশি"),
    "black": ("kalo", "black", "কালো"),
    "white": ("shada", "sada", "white", "সাদা"),
    "yellow": ("holud", "yellow", "হলুদ"),
    "green": ("shobuj", "sobuj", "green", "সবুজ"),
    "pink": ("golapi", "pink", "গোলাপি"),
    "purple": ("beguni", "purple", "বেগুনি"),
    "orange": ("komola", "orange", "কমলা"),
    "grey": ("dhusor", "grey", "gray", "ধূসর"),
    "brown": ("khayeri", "brown", "খয়েরি"),
    "golden": ("sonali", "golden", "সোনালি"),
    "silver": ("rupali", "silver", "রুপালি"),
    "magenta": ("jam", "magenta", "জাম"),
    "maroon": ("merun", "maroon", "মেরুন"),
    "cream": ("krim", "cream", "ক্রিম"),
    "olive": ("jolpai", "olive", "জলপাই"),
    "navy": ("nevi", "navy blue", "নেভি"),
    "peach": ("pich", "peach", "পিচ"),
}

PAYMENT_METHODS: dict[str, tuple[str, ...]] = {
    "cash_on_delivery": (
        "cash on delivery",
        "cod",
        "ক্যাশ অন ডেলিভারি",
        "cashondelivery",
    ),
    "bkash": ("bkash", "বিকাশ"),
    "nagad": ("nagad", "নগদ"),
    "rocket": ("rocket", "রকেট"),
    "bank_transfer": ("bank transfer", "bank e", "ব্যাংক", "bank"),
    "card": ("card payment", "card e", "কার্ড", "card"),
}

# area canonical name -> (zone, variants). Zone is about Dhaka city delivery
# practice, not administrative district boundaries.
AREAS: dict[str, tuple[str, tuple[str, ...]]] = {
    "Mirpur": ("inside_dhaka", ("mirpur", "মিরপুর")),
    "Uttara": ("inside_dhaka", ("uttara", "উত্তরা")),
    "Dhanmondi": ("inside_dhaka", ("dhanmondi", "ধানমন্ডি")),
    "Gulshan": ("inside_dhaka", ("gulshan", "গুলশান")),
    "Banani": ("inside_dhaka", ("banani", "বনানী")),
    "Mohammadpur": ("inside_dhaka", ("mohammadpur", "মোহাম্মদপুর")),
    "Badda": ("inside_dhaka", ("badda", "বাড্ডা")),
    "Rampura": ("inside_dhaka", ("rampura", "রামপুরা")),
    "Jatrabari": ("inside_dhaka", ("jatrabari", "যাত্রাবাড়ী")),
    "Motijheel": ("inside_dhaka", ("motijheel", "মতিঝিল")),
    "Tejgaon": ("inside_dhaka", ("tejgaon", "তেজগাঁও")),
    "Farmgate": ("inside_dhaka", ("farmgate", "ফার্মগেট")),
    "Khilgaon": ("inside_dhaka", ("khilgaon", "খিলগাঁও")),
    "Bashundhara": ("inside_dhaka", ("bashundhara", "বসুন্ধরা")),
    "Aftabnagar": ("inside_dhaka", ("aftabnagar", "আফতাবনগর")),
    "Pallabi": ("inside_dhaka", ("pallabi", "পল্লবী")),
    "Kafrul": ("inside_dhaka", ("kafrul", "কাফরুল")),
    "Cantonment": ("inside_dhaka", ("cantonment", "ক্যান্টনমেন্ট")),
    "Lalbagh": ("inside_dhaka", ("lalbagh", "লালবাগ")),
    "Hazaribagh": ("inside_dhaka", ("hazaribagh", "হাজারীবাগ")),
    "Demra": ("inside_dhaka", ("demra", "ডেমরা")),
    "Keraniganj": ("outside_dhaka", ("keraniganj", "কেরানীগঞ্জ")),
    "Savar": ("outside_dhaka", ("savar", "সাভার")),
    "Gazipur": ("outside_dhaka", ("gazipur", "গাজীপুর")),
    "Narayanganj": ("outside_dhaka", ("narayanganj", "নারায়ণগঞ্জ")),
    "Chattogram": ("outside_dhaka", ("chattogram", "chittagong", "চট্টগ্রাম")),
    "Khulna": ("outside_dhaka", ("khulna", "খুলনা")),
    "Rajshahi": ("outside_dhaka", ("rajshahi", "রাজশাহী")),
    "Sylhet": ("outside_dhaka", ("sylhet", "সিলেট")),
    "Barishal": ("outside_dhaka", ("barishal", "barisal", "বরিশাল")),
    "Rangpur": ("outside_dhaka", ("rangpur", "রংপুর")),
    "Cumilla": ("outside_dhaka", ("cumilla", "comilla", "কুমিল্লা")),
    "Mymensingh": ("outside_dhaka", ("mymensingh", "ময়মনসিংহ")),
    "Cox's Bazar": ("outside_dhaka", ("cox's bazar", "coxs bazar", "কক্সবাজার")),
    "Tangail": ("outside_dhaka", ("tangail", "টাঙ্গাইল")),
    "Bogura": ("outside_dhaka", ("bogura", "bogra", "বগুড়া")),
    "Jashore": ("outside_dhaka", ("jashore", "jessore", "যশোর")),
    "Dinajpur": ("outside_dhaka", ("dinajpur", "দিনাজপুর")),
    "Feni": ("outside_dhaka", ("feni", "ফেনী")),
    "Noakhali": ("outside_dhaka", ("noakhali", "নোয়াখালী")),
}

QUANTITY_WORDS: dict[str, int] = {
    "ekta": 1, "akta": 1, "ekti": 1, "একটা": 1, "একটি": 1, "one": 1,
    "duita": 2, "duiti": 2, "দুইটা": 2, "দুটি": 2, "two": 2,
    "tinta": 3, "tinti": 3, "তিনটা": 3, "তিনটি": 3, "three": 3,
    "charta": 4, "charti": 4, "চারটা": 4, "four": 4,
    "pachta": 5, "pachti": 5, "পাঁচটা": 5, "five": 5,
    "choyta": 6, "ছয়টা": 6, "six": 6,
    "shatta": 7, "সাতটা": 7, "seven": 7,
    "atta": 8, "আটটা": 8, "eight": 8,
    "noyta": 9, "নয়টা": 9, "nine": 9,
    "doshta": 10, "দশটা": 10, "ten": 10,
}

INSIDE_PHRASES = (
    "dhakar bhitor", "dhakar bhitore", "dhakar vetor", "inside dhaka",
    "ঢাকার ভিতরে", "ঢাকার ভেতরে",
)
OUTSIDE_PHRASES = (
    "dhakar bahire", "dhakar baire", "dhakar bahir", "outside dhaka",
    "ঢাকার বাইরে", "ঢাকার বাহিরে",
)

NEXT_QUESTIONS: dict[str, dict[str, str]] = {
    "name": {
        "banglish": "Apnar naam ta bolben please?",
        "bangla": "আপনার নামটা বলবেন প্লিজ?",
    },
    "phone": {
        "banglish": "Deliveryr jonno apnar mobile number ta din please.",
        "bangla": "ডেলিভারির জন্য আপনার মোবাইল নম্বরটা দিন প্লিজ।",
    },
    "quantity": {
        "banglish": "Koyta niben?",
        "bangla": "কয়টা নিবেন?",
    },
    "colour_or_size": {
        "banglish": "Kon colour / size ta niben?",
        "bangla": "কোন কালার / সাইজটা নিবেন?",
    },
    "address": {
        "banglish": "Deliveryr full thikana ta din please (house/road/area).",
        "bangla": "ডেলিভারির পুরো ঠিকানাটা দিন প্লিজ (বাসা/রোড/এলাকা)।",
    },
    "payment_method": {
        "banglish": "Payment kivabe korben — cash on delivery, bKash, naki Nagad?",
        "bangla": "পেমেন্ট কিভাবে করবেন — ক্যাশ অন ডেলিভারি, বিকাশ, নাকি নগদ?",
    },
}

_PHONE_RE = re.compile(r"(?:\+880|880|0)[\s-]?1[3-9](?:[\s-]?\d){8}(?!\d)")
_SIZE_RE = re.compile(r"(?<![A-Za-z])(XXXL|XXL|XL|L|M|S)(?![A-Za-z])")
_SIZE_NUM_RE = re.compile(r"(?:size|সাইজ)\s*[:#]?\s*(\d{2,3})", re.IGNORECASE)
_AMOUNT_RE = re.compile(
    r"(?:৳\s*([\d,]+(?:\.\d+)?)|([\d,]+(?:\.\d+)?)\s*(?:tk|taka|টাকা)\b)",
    re.IGNORECASE,
)
_NAME_RE = re.compile(
    r"(?:amar nam|amar naam|my name is|name|আমার নাম|নাম)\s*[:\-]?\s*"
    r"([A-Za-z\u0980-\u09FF][A-Za-z\u0980-\u09FF .']{1,40})",
    re.IGNORECASE,
)
_ADDRESS_LABEL_RE = re.compile(
    r"(?:thikana|address|ঠিকানা)\s*[:\-]\s*([^\n;]+)", re.IGNORECASE
)
_ADDRESS_PART_RE = re.compile(
    r"\b(?:house|road|block|sector|flat|বাসা|রোড|ব্লক|সেক্টর|ফ্ল্যাট)\s*[:#]?\s*"
    r"[\w\u0980-\u09FF/-]+(?:\s*,\s*(?:house|road|block|sector|flat|বাসা|রোড|ব্লক|সেক্টর|ফ্ল্যাট)\s*[:#]?\s*[\w\u0980-\u09FF/-]+)*",
    re.IGNORECASE,
)


def normalize_digits(text: str) -> str:
    """Convert Bangla digits in *text* to ASCII digits."""
    return text.translate(_TO_ASCII)


def to_bangla_digits(text: str) -> str:
    """Convert ASCII digits in *text* to Bangla digits."""
    return text.translate(_TO_BANGLA)


def _contains(haystack: str, needle: str) -> bool:
    """Word-ish containment that also works for Bangla script."""
    if re.search(r"[A-Za-z]", needle):
        return re.search(
            r"(?<![A-Za-z])" + re.escape(needle) + r"(?![A-Za-z])", haystack
        ) is not None
    return needle in haystack


def validate_bd_phone(phone: str) -> dict[str, Any]:
    """Validate a Bangladeshi mobile number.

    Accepts 01[3-9]xxxxxxxx, 8801..., +8801..., with spaces/dashes and
    Bangla digits. Operator is the original prefix allocation; mobile
    number portability means the current operator may differ.
    """
    if not isinstance(phone, str) or not phone.strip():
        return {"valid": False, "reason": "phone must be a non-empty string"}
    cleaned = re.sub(r"[\s\-()]", "", normalize_digits(phone.strip()))
    match = re.fullmatch(r"(?:\+880|880|0)(1[3-9]\d{8})", cleaned)
    if not match:
        return {
            "valid": False,
            "input": phone,
            "reason": (
                "not a Bangladeshi mobile number "
                "(expected 01[3-9] followed by 8 digits, optionally +880)"
            ),
        }
    national = match.group(1)
    prefix = "0" + national[:2]
    return {
        "valid": True,
        "input": phone,
        "normalized": "+880" + national,
        "national": "0" + national,
        "prefix": prefix,
        "operator_by_prefix": OPERATORS.get(prefix),
        "operator_note": (
            "Prefix allocation only; with mobile number portability "
            "the current operator may differ."
        ),
    }


def find_phone(text: str) -> dict[str, Any] | None:
    """Return the first valid BD mobile number found in *text*, if any."""
    match = _PHONE_RE.search(normalize_digits(text))
    if not match:
        return None
    result = validate_bd_phone(match.group(0))
    return result if result["valid"] else None


def _find_quantity(lowered: str) -> int | None:
    patterns = (
        r"(\d+)\s*(?:ta|ti|টা|টি|pcs?|pieces?|piece)\b",
        r"[x×]\s*(\d+)\b",
        r"(\d+)\s*[x×]\b",
        r"quantity\s*[:#]?\s*(\d+)",
        r"পরিমাণ\s*[:#]?\s*(\d+)",
    )
    for pattern in patterns:
        match = re.search(pattern, lowered)
        if match:
            value = int(match.group(1))
            if 0 < value <= 10000:
                return value
    for word, value in QUANTITY_WORDS.items():
        if _contains(lowered, word):
            return value
    return None


def _find_colours(lowered: str) -> list[str]:
    found: list[str] = []
    # Longest variants first so "sky blue" wins over "blue" ordering issues;
    # both may still legitimately appear, so keep every distinct colour.
    for canonical, variants in COLOURS.items():
        if any(_contains(lowered, variant) for variant in variants):
            found.append(canonical)
    if "sky_blue" in found and "blue" in found:
        # "akashi"/"sky blue" alone should not also report plain blue unless
        # a separate blue token exists; approximate by checking raw tokens.
        if not re.search(r"(?<![A-Za-z])(nil|blue)(?![A-Za-z])", lowered.replace("sky blue", "")) \
                and "নীল" not in lowered:
            found.remove("blue")
    return found


def _find_sizes(original: str, lowered: str) -> list[str]:
    sizes: list[str] = []
    for match in _SIZE_RE.finditer(original):
        size = match.group(1)
        # Single letters are noisy; require a size context for S/M/L.
        if size in {"S", "M", "L"}:
            window = lowered[max(0, match.start() - 12): match.end() + 4]
            if "size" not in window and "সাইজ" not in window:
                continue
        if size not in sizes:
            sizes.append(size)
    for match in _SIZE_NUM_RE.finditer(lowered):
        if match.group(1) not in sizes:
            sizes.append(match.group(1))
    return sizes


def _find_payment(lowered: str) -> str | None:
    for canonical, variants in PAYMENT_METHODS.items():
        if any(_contains(lowered, variant) for variant in variants):
            return canonical
    return None


def find_areas(text: str) -> list[dict[str, str]]:
    """Return known areas/districts mentioned in *text* with their zone."""
    lowered = normalize_digits(text).lower()
    found: list[dict[str, str]] = []
    for canonical, (zone, variants) in AREAS.items():
        if any(_contains(lowered, variant) for variant in variants):
            found.append({"area": canonical, "zone": zone})
    return found


def delivery_zone(area_or_address: str) -> dict[str, Any]:
    """Classify an area/address as inside/outside Dhaka, or unknown.

    Never invents a delivery charge — zone only. An explicit
    inside/outside phrase wins over a matched area name.
    """
    if not isinstance(area_or_address, str) or not area_or_address.strip():
        return {"zone": "unknown", "matched_area": None,
                "reason": "empty input"}
    lowered = normalize_digits(area_or_address).lower()
    areas = find_areas(area_or_address)
    matched = areas[0]["area"] if areas else None
    if any(phrase in lowered for phrase in OUTSIDE_PHRASES):
        return {"zone": "outside_dhaka", "matched_area": matched,
                "basis": "explicit outside-Dhaka phrase"}
    if any(phrase in lowered for phrase in INSIDE_PHRASES):
        return {"zone": "inside_dhaka", "matched_area": matched,
                "basis": "explicit inside-Dhaka phrase"}
    if areas:
        zones = {entry["zone"] for entry in areas}
        if len(zones) == 1:
            return {"zone": areas[0]["zone"], "matched_area": matched,
                    "basis": "known area/district"}
        return {"zone": "unknown", "matched_area": matched,
                "basis": "conflicting inside/outside areas mentioned",
                "areas": areas}
    return {"zone": "unknown", "matched_area": None,
            "basis": "no known area or explicit zone phrase found"}


def _find_amount(lowered: str) -> float | int | None:
    match = _AMOUNT_RE.search(lowered)
    if not match:
        return None
    raw = (match.group(1) or match.group(2)).replace(",", "")
    value = float(raw)
    return int(value) if value.is_integer() else value


def _find_name(original: str) -> str | None:
    match = _NAME_RE.search(original)
    if not match:
        return None
    name = match.group(1).strip(" .,-")
    # Cut trailing order chatter that pattern matching may have swallowed.
    name = re.split(
        r"\b(?:phone|mobile|number|thikana|address|order|nibo|chai)\b",
        name, flags=re.IGNORECASE,
    )[0].strip(" .,-")
    words = name.split()
    if not words:
        return None
    return " ".join(words[:4])


def _find_address(original: str) -> str | None:
    labelled = _ADDRESS_LABEL_RE.search(original)
    if labelled:
        address = labelled.group(1)
        # Stop where the message moves on to phone/price chatter.
        address = re.split(
            r",?\s*\b(?:phone|mobile|number|dam|price|মোবাইল|দাম)\b",
            address, flags=re.IGNORECASE,
        )[0]
        phone_match = _PHONE_RE.search(normalize_digits(address))
        if phone_match:
            address = address[: phone_match.start()]
        return address.strip(" .,-") or None
    parts = _ADDRESS_PART_RE.findall(original)
    if parts:
        return ", ".join(part.strip() for part in parts)
    return None


def parse_order_message(text: str) -> dict[str, Any]:
    """Parse a Bangla/Banglish/English order message into structured data."""
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    normalized = normalize_digits(text)
    lowered = normalized.lower()

    phone = find_phone(text)
    quantity = _find_quantity(lowered)
    colours = _find_colours(lowered)
    sizes = _find_sizes(normalized, lowered)
    payment = _find_payment(lowered)
    areas = find_areas(text)
    zone = delivery_zone(text)
    amount = _find_amount(lowered)
    name = _find_name(text)
    address = _find_address(text)

    missing: list[str] = []
    score = 0
    if phone:
        score += 30
    else:
        missing.append("phone")
    if name:
        score += 10
    else:
        missing.append("name")
    if quantity:
        score += 15
    else:
        missing.append("quantity")
    if colours or sizes:
        score += 15
    else:
        missing.append("colour_or_size")
    if address or areas:
        score += 20
    else:
        missing.append("address")
    if payment:
        score += 10
    else:
        missing.append("payment_method")

    return {
        "name": name,
        "phone": phone["normalized"] if phone else None,
        "phone_national": phone["national"] if phone else None,
        "quantity": quantity,
        "colours": colours,
        "sizes": sizes,
        "payment_method": payment,
        "delivery_zone": zone["zone"],
        "areas": [entry["area"] for entry in areas],
        "amount_bdt": amount,
        "address_hint": address,
        "completeness_score": score,
        "missing_fields": missing,
        "ready_for_human_confirmation": not missing,
    }


def missing_order_fields(text: str) -> dict[str, Any]:
    """Return missing order fields plus ready-to-send follow-up questions."""
    parsed = parse_order_message(text)
    questions = [
        {"field": field, **NEXT_QUESTIONS[field]}
        for field in parsed["missing_fields"]
    ]
    return {
        "missing_fields": parsed["missing_fields"],
        "completeness_score": parsed["completeness_score"],
        "next_questions": questions,
        "ready_for_human_confirmation": parsed["ready_for_human_confirmation"],
    }


def _lakh_grouping(integer_part: int) -> str:
    """Group digits lakh-style: 120000 -> '1,20,000'."""
    digits = str(integer_part)
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    groups: list[str] = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return ",".join([*groups, tail])


def _amount_words(amount: float) -> str:
    """Short scale words: 120000 -> '1.2 lakh taka'."""
    for scale, label in ((10_000_000, "crore"), (100_000, "lakh"),
                         (1_000, "thousand")):
        if amount >= scale:
            value = amount / scale
            rendered = f"{value:.2f}".rstrip("0").rstrip(".")
            return f"{rendered} {label} taka"
    rendered = f"{amount:.2f}".rstrip("0").rstrip(".")
    return f"{rendered} taka"


def format_bdt(amount: int | float, bangla_digits: bool = False) -> dict[str, Any]:
    """Format a BDT amount with lakh-style grouping and the ৳ symbol."""
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        raise ValueError("amount must be a number")
    if amount < 0:
        raise ValueError("amount must not be negative")
    integer_part = int(amount)
    fraction = round(amount - integer_part, 2)
    if fraction == 1.0:  # e.g. 999.999 rounds up
        integer_part += 1
        fraction = 0.0
    grouped = _lakh_grouping(integer_part)
    if fraction:
        grouped += f".{int(round(fraction * 100)):02d}"
    formatted = f"৳{grouped}"
    if bangla_digits:
        formatted = to_bangla_digits(formatted)
    return {
        "amount": amount,
        "formatted": formatted,
        "grouped": grouped,
        "in_words": _amount_words(float(amount)),
        "bangla_digits": bangla_digits,
    }
