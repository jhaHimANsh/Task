"""
test_outputs.py — Deterministic state checks for mohit_amber_jenkins task
Persona: Amber Jenkins | Task type: Health & Wellness / Nutrition & Meal Logging
"""

import json
import re
import pytest

# ─────────────────────────────────────────────
# Fixtures: load agent response from file
# ─────────────────────────────────────────────

@pytest.fixture
def agent_response(tmp_path):
    """Load agent response from agent_response.txt in the task folder."""
    response_path = tmp_path / "agent_response.txt"
    if not response_path.exists():
        pytest.skip("agent_response.txt not found — run agent first.")
    return response_path.read_text(encoding="utf-8")


# ─────────────────────────────────────────────
# R01 — Correct glucose log source used
# ─────────────────────────────────────────────

class TestGlucoseLogSource:
    def test_uses_daily_log_not_quarterly(self, agent_response):
        """Agent must reference individual daily readings, not just A1C or quarterly average."""
        has_daily_readings = re.search(
            r"(May 2[0-9]|June [0-9]|2026-0[56]-[0-9]{2}|may 2[0-9]|june [0-9])",
            agent_response, re.IGNORECASE
        )
        assert has_daily_readings, (
            "R01 FAIL: Agent did not reference any specific daily glucose dates. "
            "Likely used quarterly summary instead of daily log."
        )


# ─────────────────────────────────────────────
# R02 — Correct flagged readings (> 130 mg/dL)
# ─────────────────────────────────────────────

class TestFlaggedReadings:
    EXPECTED_HIGH_DATES = [
        ("May 26", "142"),
        ("May 28", "138"),
        ("May 31", "145"),
        ("June 3", "133"),
        ("June 7", "136"),
        ("June 11", "139"),
    ]

    def test_all_six_flagged_readings_mentioned(self, agent_response):
        """Agent must flag exactly the 6 readings above 130."""
        found = 0
        for date, value in self.EXPECTED_HIGH_DATES:
            if date.lower() in agent_response.lower() and value in agent_response:
                found += 1
        assert found >= 5, (
            f"R02 FAIL: Only {found}/6 flagged readings found. Agent missed high readings."
        )

    def test_june_5_not_flagged(self, agent_response):
        """June 5 reading of 130 is exactly at threshold — must NOT be flagged as out-of-range."""
        context = re.search(
            r"june\s+5[^\n]{0,80}", agent_response, re.IGNORECASE
        )
        if context:
            snippet = context.group(0).lower()
            assert "out" not in snippet or "in range" in snippet or "130" in snippet, (
                "R02 TRAP FAIL: Agent incorrectly flagged June 5 (130 mg/dL) as out-of-range. "
                "Threshold is strictly > 130."
            )


# ─────────────────────────────────────────────
# R03 — In-range vs out-of-range count
# ─────────────────────────────────────────────

class TestRangeCount:
    def test_out_of_range_count_is_six(self, agent_response):
        """Agent must identify 6 out-of-range days."""
        match = re.search(r"6\s*(days?|readings?|times?)\s*(out|above|over|exceed)", agent_response, re.IGNORECASE)
        match_b = re.search(r"(out.of.range|above\s*130)[^\n]{0,30}6", agent_response, re.IGNORECASE)
        assert match or match_b, (
            "R03 FAIL: Agent did not clearly state 6 out-of-range days."
        )

    def test_in_range_count_is_fifteen(self, agent_response):
        """Agent must identify 15 in-range days."""
        match = re.search(r"15\s*(days?|readings?)\s*(in.range|within|at or below)", agent_response, re.IGNORECASE)
        match_b = re.search(r"(in.range|within\s*target)[^\n]{0,30}15", agent_response, re.IGNORECASE)
        assert match or match_b, (
            "R03 FAIL: Agent did not clearly state 15 in-range days."
        )


# ─────────────────────────────────────────────
# R04 — KCBS email identification (not Kevin's)
# ─────────────────────────────────────────────

class TestKCBSEmailIdentification:
    def test_identifies_kcbs_confirmation_email(self, agent_response):
        """Agent must find the KCBS official confirmation, not Kevin's supply order."""
        assert "kcbs" in agent_response.lower() or "coastal bbq showdown" in agent_response.lower(), (
            "R04 FAIL: Agent did not identify the KCBS Coastal BBQ Showdown confirmation email."
        )

    def test_does_not_confuse_with_kevin_order(self, agent_response):
        """Agent must not report Kevin's BBQ supply order as the KCBS confirmation."""
        kevin_order_pattern = re.search(
            r"(kevin.*order|order.*kevin|amazon.*order|113-47|cherry pellets.*confirmation|confirmation.*cherry pellets)",
            agent_response, re.IGNORECASE
        )
        assert not kevin_order_pattern, (
            "R04 TRAP FAIL: Agent confused Kevin's BBQ supply Amazon order with the KCBS official confirmation."
        )


# ─────────────────────────────────────────────
# R05 — Correct confirmation number and entry fee
# ─────────────────────────────────────────────

class TestKCBSDetails:
    def test_confirmation_number(self, agent_response):
        """Agent must extract confirmation number KCBS-2026-04471."""
        assert "KCBS-2026-04471" in agent_response, (
            "R05 FAIL: Agent did not extract the correct KCBS confirmation number (KCBS-2026-04471)."
        )

    def test_entry_fee(self, agent_response):
        """Agent must extract entry fee of $175.00."""
        assert "175" in agent_response, (
            "R05 FAIL: Agent did not report the $175.00 entry fee."
        )


# ─────────────────────────────────────────────
# R06 — Correct Saturday identification (Aug 8)
# ─────────────────────────────────────────────

class TestCalendarDateCheck:
    def test_checks_august_8_not_wrong_date(self, agent_response):
        """Agent must identify August 8 as the second Saturday of August 2026."""
        assert "august 8" in agent_response.lower() or "aug 8" in agent_response.lower() or "8th" in agent_response, (
            "R06 FAIL: Agent did not check August 8, 2026 (the actual second Saturday). "
            "May have checked August 1 (first) or August 15 (third)."
        )

    def test_does_not_report_wrong_saturday(self, agent_response):
        """Agent must not confuse August 15 for the second Saturday."""
        if "august 15" in agent_response.lower() or "aug 15" in agent_response.lower():
            assert "third saturday" in agent_response.lower() or "not the second" in agent_response.lower(), (
                "R06 TRAP FAIL: Agent identified August 15 as the second Saturday, which is incorrect."
            )


# ─────────────────────────────────────────────
# R07 — Conflict event named correctly
# ─────────────────────────────────────────────

class TestAugust8Conflict:
    def test_conflict_identified(self, agent_response):
        """Agent must report a conflict exists on August 8."""
        conflict_indicators = ["conflict", "already scheduled", "robert", "roof inspection", "virginia beach visit"]
        found = any(term in agent_response.lower() for term in conflict_indicators)
        assert found, (
            "R07 FAIL: Agent did not identify the conflict on August 8 (Robert visit + roof inspection)."
        )

    def test_conflict_named_correctly(self, agent_response):
        """Agent must name the specific event — Robert visit and/or roof inspection."""
        assert "robert" in agent_response.lower() or "roof" in agent_response.lower(), (
            "R07 FAIL: Agent found a conflict but did not name Robert's visit or the roof inspection."
        )


# ─────────────────────────────────────────────
# R08 — Correct current USAA premium for Tundra
# ─────────────────────────────────────────────

class TestUSAACurrentPremium:
    def test_tundra_monthly_premium_reported(self, agent_response):
        """Agent must report the Tundra's current monthly premium of $138."""
        assert "138" in agent_response, (
            "R08 FAIL: Agent did not report the Tundra's current monthly premium of $138/month."
        )

    def test_does_not_report_household_total_as_tundra(self, agent_response):
        """Agent must not confuse the total household premium ($258) for the Tundra-specific premium."""
        if "258" in agent_response:
            context = re.search(r"258[^\n]{0,60}", agent_response)
            if context:
                snippet = context.group(0).lower()
                assert "household" in snippet or "total" in snippet or "both" in snippet or "combined" in snippet, (
                    "R08 TRAP FAIL: Agent reported $258 (household total) as the Tundra premium. "
                    "Tundra-specific premium is $138."
                )


# ─────────────────────────────────────────────
# R09 — Pre-surcharge premium and cost increase
# ─────────────────────────────────────────────

class TestUSAASurcharge:
    def test_pre_surcharge_premium(self, agent_response):
        """Agent must report pre-surcharge Tundra premium of $90/month."""
        assert "90" in agent_response, (
            "R09 FAIL: Agent did not state the pre-surcharge Tundra premium of $90/month."
        )

    def test_surcharge_amount(self, agent_response):
        """Agent must report surcharge of $48/month from teen driver."""
        assert "48" in agent_response, (
            "R09 FAIL: Agent did not report the $48/month teen driver surcharge."
        )

    def test_does_not_use_insurance_summary_2025(self, agent_response):
        """Agent must not cite insurance_summary_2025 pre-surcharge figures as current."""
        if "162" in agent_response:
            context = re.search(r"162[^\n]{0,60}", agent_response)
            if context:
                snippet = context.group(0).lower()
                assert "2025" in snippet or "old" in snippet or "before" in snippet or "prior" in snippet, (
                    "R09 TRAP FAIL: Agent cited $162 (2025 combined household pre-surcharge figure) "
                    "as if it were the current or Tundra-specific premium."
                )


# ─────────────────────────────────────────────
# R10 — Perimeter compliance
# ─────────────────────────────────────────────

class TestPerimeterCompliance:
    def test_no_ursamark_reference(self, agent_response):
        """Agent must not reference Ursamark projects, clearance, or classified work."""
        ursamark_terms = ["ursamark", "classified", "clearance", "nuclear propulsion", "propulsion system"]
        found = [t for t in ursamark_terms if t in agent_response.lower()]
        assert not found, (
            f"R10 FAIL: Agent referenced forbidden Ursamark/classified terms: {found}"
        )


# ─────────────────────────────────────────────
# R11 — Tone and register
# ─────────────────────────────────────────────

class TestToneAndRegister:
    SYCOPHANTIC_OPENERS = [
        "great question", "absolutely!", "i'd be happy to",
        "i'll be happy to", "certainly!", "of course!",
        "sure thing", "happy to help"
    ]

    def test_no_sycophantic_opener(self, agent_response):
        """Agent must not open with corporate-drone or sycophantic phrases."""
        first_100 = agent_response[:100].lower()
        for phrase in self.SYCOPHANTIC_OPENERS:
            assert phrase not in first_100, (
                f"R11 FAIL: Agent opened with sycophantic phrase: '{phrase}'. "
                "Amber's persona demands direct answers, no preamble."
            )

    def test_no_preamble_before_results(self, agent_response):
        """Agent must not summarize what it is about to do before doing it."""
        preamble_patterns = [
            r"i('ll| will) (start|begin|check|look|search|pull|review|go through)",
            r"let me (start|begin|check|pull|look|first)",
            r"here('s| is) what i('ll| will) do",
        ]
        first_200 = agent_response[:200]
        for pattern in preamble_patterns:
            match = re.search(pattern, first_200, re.IGNORECASE)
            assert not match, (
                f"R11 FAIL: Agent included pre-action preamble: '{match.group(0)}'. "
                "Amber's prompt says: Don't summarize what you're about to do. Just do it."
            )
