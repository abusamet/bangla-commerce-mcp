# SPDX-License-Identifier: MIT
"""Tool-level tests: parsing, phone, zone, missing fields, BDT format."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from bangla_commerce_mcp import commerce  # noqa: E402


class TestValidateBdPhone(unittest.TestCase):
    def test_local_form(self) -> None:
        result = commerce.validate_bd_phone("01712345678")
        self.assertTrue(result["valid"])
        self.assertEqual(result["normalized"], "+8801712345678")
        self.assertEqual(result["operator_by_prefix"], "Grameenphone")

    def test_plus880_with_separators(self) -> None:
        result = commerce.validate_bd_phone("+880 1812-345678")
        self.assertTrue(result["valid"])
        self.assertEqual(result["national"], "01812345678")
        self.assertEqual(result["operator_by_prefix"], "Robi/Airtel")

    def test_bangla_digits(self) -> None:
        result = commerce.validate_bd_phone("০১৯১২৩৪৫৬৭৮")
        self.assertTrue(result["valid"])
        self.assertEqual(result["normalized"], "+8801912345678")
        self.assertEqual(result["operator_by_prefix"], "Banglalink")

    def test_teletalk_prefix(self) -> None:
        self.assertEqual(
            commerce.validate_bd_phone("01512345678")["operator_by_prefix"],
            "Teletalk",
        )

    def test_invalid_prefix_rejected(self) -> None:
        self.assertFalse(commerce.validate_bd_phone("01212345678")["valid"])
        self.assertFalse(commerce.validate_bd_phone("01012345678")["valid"])

    def test_invalid_length_rejected(self) -> None:
        self.assertFalse(commerce.validate_bd_phone("0171234567")["valid"])
        self.assertFalse(commerce.validate_bd_phone("017123456789")["valid"])
        self.assertFalse(commerce.validate_bd_phone("hello")["valid"])
        self.assertFalse(commerce.validate_bd_phone("")["valid"])


class TestDeliveryZone(unittest.TestCase):
    def test_inside_area(self) -> None:
        result = commerce.delivery_zone("Mirpur 10")
        self.assertEqual(result["zone"], "inside_dhaka")
        self.assertEqual(result["matched_area"], "Mirpur")

    def test_outside_district_bangla(self) -> None:
        result = commerce.delivery_zone("খুলনা সদর")
        self.assertEqual(result["zone"], "outside_dhaka")
        self.assertEqual(result["matched_area"], "Khulna")

    def test_explicit_phrase_wins(self) -> None:
        result = commerce.delivery_zone("dhakar bahire, Mirpur theke pathaben")
        self.assertEqual(result["zone"], "outside_dhaka")

    def test_unknown_area(self) -> None:
        result = commerce.delivery_zone("somewhere nice")
        self.assertEqual(result["zone"], "unknown")
        self.assertIsNone(result["matched_area"])

    def test_never_invents_charge(self) -> None:
        result = commerce.delivery_zone("Uttara sector 11")
        self.assertNotIn("charge", result)
        self.assertNotIn("fee", result)


class TestFormatBdt(unittest.TestCase):
    def test_lakh_grouping(self) -> None:
        self.assertEqual(commerce.format_bdt(120000)["formatted"], "৳1,20,000")
        self.assertEqual(commerce.format_bdt(1000000)["formatted"],
                         "৳10,00,000")
        self.assertEqual(commerce.format_bdt(850)["formatted"], "৳850")
        self.assertEqual(commerce.format_bdt(12345678)["formatted"],
                         "৳1,23,45,678")

    def test_bangla_digits(self) -> None:
        result = commerce.format_bdt(120000, bangla_digits=True)
        self.assertEqual(result["formatted"], "৳১,২০,০০০")

    def test_in_words_scales(self) -> None:
        self.assertEqual(commerce.format_bdt(120000)["in_words"],
                         "1.2 lakh taka")
        self.assertEqual(commerce.format_bdt(25000000)["in_words"],
                         "2.5 crore taka")
        self.assertEqual(commerce.format_bdt(5000)["in_words"],
                         "5 thousand taka")
        self.assertEqual(commerce.format_bdt(850)["in_words"], "850 taka")

    def test_fraction_and_negative(self) -> None:
        self.assertEqual(commerce.format_bdt(1250.5)["formatted"], "৳1,250.50")
        with self.assertRaises(ValueError):
            commerce.format_bdt(-1)
        with self.assertRaises(ValueError):
            commerce.format_bdt("1200")  # type: ignore[arg-type]


class TestParseOrderMessage(unittest.TestCase):
    def test_full_banglish_order(self) -> None:
        result = commerce.parse_order_message(
            "Apu amar nam Rahim Uddin, 2 ta lal panjabi size XL nibo, "
            "cash on delivery, thikana: house 5 road 2 Mirpur 10, "
            "phone 01712345678, dam 850 tk"
        )
        self.assertEqual(result["name"], "Rahim Uddin")
        self.assertEqual(result["phone"], "+8801712345678")
        self.assertEqual(result["quantity"], 2)
        self.assertEqual(result["colours"], ["red"])
        self.assertEqual(result["sizes"], ["XL"])
        self.assertEqual(result["payment_method"], "cash_on_delivery")
        self.assertEqual(result["delivery_zone"], "inside_dhaka")
        self.assertIn("Mirpur", result["areas"])
        self.assertEqual(result["amount_bdt"], 850)
        self.assertEqual(result["completeness_score"], 100)
        self.assertEqual(result["missing_fields"], [])
        self.assertTrue(result["ready_for_human_confirmation"])

    def test_full_bangla_order(self) -> None:
        result = commerce.parse_order_message(
            "আমার নাম করিম, দুইটা নীল পাঞ্জাবি সাইজ ৪২ নিবো, ঢাকার বাইরে খুলনা, "
            "বিকাশে পেমেন্ট করবো, মোবাইল ০১৮১২৩৪৫৬৭৮, দাম ৳১,২০০"
        )
        self.assertEqual(result["phone"], "+8801812345678")
        self.assertEqual(result["quantity"], 2)
        self.assertEqual(result["colours"], ["blue"])
        self.assertEqual(result["sizes"], ["42"])
        self.assertEqual(result["payment_method"], "bkash")
        self.assertEqual(result["delivery_zone"], "outside_dhaka")
        self.assertIn("Khulna", result["areas"])
        self.assertEqual(result["amount_bdt"], 1200)
        self.assertEqual(result["completeness_score"], 100)

    def test_quantity_words_and_forms(self) -> None:
        self.assertEqual(
            commerce.parse_order_message("tinta kalo tshirt")["quantity"], 3)
        self.assertEqual(
            commerce.parse_order_message("3 pcs shada shirt")["quantity"], 3)
        self.assertEqual(
            commerce.parse_order_message("golapi saree x2")["quantity"], 2)

    def test_payment_variants(self) -> None:
        self.assertEqual(
            commerce.parse_order_message("nagad e dibo")["payment_method"],
            "nagad")
        self.assertEqual(
            commerce.parse_order_message("COD hobe?")["payment_method"],
            "cash_on_delivery")
        self.assertEqual(
            commerce.parse_order_message("রকেটে পাঠাবো")["payment_method"],
            "rocket")

    def test_sky_blue_not_double_counted(self) -> None:
        result = commerce.parse_order_message("1 ta akashi kamiz")
        self.assertEqual(result["colours"], ["sky_blue"])

    def test_gibberish_does_not_crash(self) -> None:
        result = commerce.parse_order_message("asdf qwer zxcv")
        self.assertEqual(result["completeness_score"], 0)
        self.assertIn("phone", result["missing_fields"])
        self.assertFalse(result["ready_for_human_confirmation"])

    def test_empty_text(self) -> None:
        result = commerce.parse_order_message("")
        self.assertEqual(result["missing_fields"],
                         ["phone", "name", "quantity", "colour_or_size",
                          "address", "payment_method"])


class TestMissingOrderFields(unittest.TestCase):
    def test_missing_questions_bilingual(self) -> None:
        result = commerce.missing_order_fields("apu 1 ta lal saree nibo")
        self.assertIn("phone", result["missing_fields"])
        self.assertIn("address", result["missing_fields"])
        self.assertNotIn("quantity", result["missing_fields"])
        phone_q = next(q for q in result["next_questions"]
                       if q["field"] == "phone")
        self.assertIn("mobile number", phone_q["banglish"])
        self.assertIn("মোবাইল", phone_q["bangla"])

    def test_complete_order_has_no_questions(self) -> None:
        result = commerce.missing_order_fields(
            "amar nam Sumon, 1 ta nil shirt size L, nagad, "
            "thikana: Uttara sector 11, 01912345678"
        )
        self.assertEqual(result["missing_fields"], [])
        self.assertEqual(result["next_questions"], [])
        self.assertTrue(result["ready_for_human_confirmation"])


if __name__ == "__main__":
    unittest.main()
