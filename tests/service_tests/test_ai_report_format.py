from app.services import ai_report_format as reports


def test_markdown_headers_lists_and_wrapped_lines_preserve_meaning():
    text = """**SUMMARY:**
- **Main finding:** GPU ran hot in 5.2% of valid readings.
- **Change:** GPU average was 3 degrees lower than last week.
- **Next step:** Check cooling during the next game.
- **Coverage:** 47.4 hours observed; offline time is unknown.

## ISSUES
- **GPU temperature:** Peak 88 C.
  Temperature alone does not confirm throttling.

**RECOMMENDATIONS:**
- 1. **Check cooling:** Watch temperatures during a game.
  Check fan operation if the high readings recur.
- 2. **Keep monitoring:** Include normal workloads.
"""
    sections = reports.split_sections(text)
    assert len(sections["summary"].split("\n\n")) == 4
    assert sections["summary"].startswith("**Main finding:**")
    assert len(sections["issues"]) == 1
    assert "does not confirm" in sections["issues"][0]
    assert len(sections["recommendations"]) == 2
    assert sections["recommendations"][0].startswith("**Check cooling:**")
    html = reports.report_html(text)
    assert "<b>Main finding:</b>" in html
    assert "<ol " in html
    assert "**" not in html
    assert "1. " not in html


def test_cached_long_summary_reflows_without_losing_observations():
    text = "First observation. Second observation. Third observation. Fourth observation. Fifth observation."
    html = reports.render_section(text)
    assert html.count("<p ") == 3
    for observation in text.split(". "):
        assert observation in html


def test_provider_content_cannot_embed_html_images_links_or_local_files():
    text = 'SUMMARY: **GPU:** <script>alert(1)</script><img src="file:///private"> ![remote](https://tracker.example/pixel)'
    html = reports.report_html(text)
    assert "<b>GPU:</b>" in html
    assert "&lt;script&gt;" in html
    assert "&lt;img" in html
    assert "<img" not in html
    assert "<script" not in html
    assert "<a " not in html
    assert "tracker.example" not in html


def test_only_exact_section_headers_split_a_report_and_preface_is_preserved_in_export():
    text = 'AI report: Groq / test-model; generated today\n\nSUMMARY: Issues are limited to GPU heat.\nRecommendations depend on workload.\n\nISSUES: **Heat:** Check under load.'
    sections = reports.split_sections(text)
    assert "Recommendations depend on workload" in sections["summary"]
    html = reports.report_html(text)
    assert "Groq / test-model" in html
    assert "<b>Heat:</b>" in html


def test_summary_placeholder_is_not_shown_alongside_real_content():
    sections = reports.split_sections("SUMMARY: no summary returned\nActual measured finding.")
    assert sections["summary"] == "Actual measured finding."
