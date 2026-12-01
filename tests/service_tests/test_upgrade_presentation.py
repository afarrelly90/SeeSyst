from app.services.upgrade_presentation import advice_model


def test_numbered_options_keep_wrapped_fields_and_complete_evidence():
    text = """SUMMARY:
**Upgrade priority:** Check memory before spending.
**Confidence:** Limited monitoring.
RECOMMENDATIONS:
1. **Memory check:** Review heavy apps. **Why:** Memory was high. **Also needed:** No purchase yet.
   **Verify:** Repeat the workload.
2. **CPU check:** Use frame times, not average utilisation alone.
ISSUES:
- **Coverage:** Offline time is unknown.
"""
    model = advice_model(text)
    assert model["priority"] == "Check memory before spending."
    assert len(model["options"]) == 2
    assert model["options"][0]["title"] == "Memory check"
    assert ("Also needed", "No purchase yet.") in model["options"][0]["fields"]
    assert ("Verify", "Repeat the workload.") in model["options"][0]["fields"]
    assert model["checks"] == [("Coverage", "Offline time is unknown.")]


def test_legacy_paragraphs_and_untrusted_markup_remain_available_as_literal_text():
    text = 'SUMMARY: Older report with <img src="file:///private"> and an uncertain conclusion.\nRECOMMENDATIONS: Check the workload first.'
    model = advice_model(text)
    assert '<img src="file:///private">' in model["priority"]
    assert model["options"][0]["body"] == "Check the workload first."
    assert model["full_text"].startswith("SUMMARY:")
