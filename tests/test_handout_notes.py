"""Speaker notes in a handout PDF: reading them, printing them, checking them.

PowerPoint stores presenter notes as PDF text annotations, which pdftotext and
every other page-text extractor skip. The fixture imitates that export (see
``tests/fixtures/make_handout_pdf.py``): page 1 and page 3 carry notes, page 2
has none, and page 3 also holds an empty note, a highlight and a note with
another title.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from lecture2notes import exit_codes
from lecture2notes.acceptance import check
from lecture2notes.cli.main import main
from lecture2notes.notes import guideline
from lecture2notes.notes import handout as handout_mod
from lecture2notes.notes import review as review_mod
from lecture2notes.notes.render import render_skeleton

pytest.importorskip("pymupdf", reason="speaker notes need PyMuPDF (lecture2notes[handout])")

FIXTURES = Path(__file__).parent / "fixtures"
HANDOUT = FIXTURES / "handout_speaker_notes.pdf"
DOC = FIXTURES / "note_doc.json"
STEM = "20240115 demo talk"


@pytest.fixture()
def no_pymupdf(monkeypatch):
    monkeypatch.setattr(handout_mod, "_import_pymupdf", lambda: None)


@pytest.fixture()
def lecture(tmp_path):
    """An expanded note whose lecture has the fixture handout as <stem>.pdf."""
    from conftest import expand_note

    document = json.loads(DOC.read_text(encoding="utf-8"))
    json_path = tmp_path / ("%s.json" % STEM)
    json_path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "frames").mkdir()
    (tmp_path / "frames" / "demo-0001.png").write_bytes(b"\x89PNG\r\n\x1a\n")
    (tmp_path / ("%s.srt" % STEM)).write_text(
        "1\n00:00:00,000 --> 00:00:20,000\nkaimuzepholvarnijqetsudbyxcgw\n\n",
        encoding="utf-8",
    )
    note_path = tmp_path / ("%s.v4.md" % STEM)
    note_path.write_text(
        expand_note(render_skeleton(document, style="faithful", stem=STEM)),
        encoding="utf-8", newline="\n",
    )
    shutil.copyfile(HANDOUT, tmp_path / ("%s.pdf" % STEM))
    return json_path, note_path


def _append(note_path: Path, text: str) -> None:
    note_path.write_text(
        note_path.read_text(encoding="utf-8") + "\n" + text + "\n",
        encoding="utf-8", newline="\n",
    )


def _handout_findings(report):
    return [f for f in report.findings if f.code == "handout_notes"]


# --- reading -----------------------------------------------------------------


def test_every_text_annotation_with_content_is_read_with_its_page_and_title():
    found = handout_mod.read_speaker_notes(HANDOUT)
    assert found.problem == ""
    assert [(n.page, n.title) for n in found.notes] == [
        (1, "簡報者備註"), (3, "簡報者備註"), (3, "Reviewer"),
    ]
    assert found.pages == [1, 3]


def test_powerpoint_carriage_returns_become_line_breaks():
    first = handout_mod.read_speaker_notes(HANDOUT).notes[0]
    assert "\r" not in first.text
    assert first.text == (
        "4% vs 24% were finally diagnosed as Stage II-III.\n\n"
        "Not progression to Stage II-III."
    )


def test_empty_notes_and_other_annotation_types_are_skipped():
    texts = [n.text for n in handout_mod.read_speaker_notes(HANDOUT).notes]
    assert all(texts)
    assert len(texts) == 3  # not the empty note, not the highlight


def test_clean_text_collapses_runs_of_blank_lines():
    assert handout_mod.clean_text("a\r\r\r\rb\r\n") == "a\n\nb"


def test_no_handout_is_not_a_problem():
    found = handout_mod.read_speaker_notes(None)
    assert found.path is None and found.notes == [] and found.problem == ""


def test_a_missing_handout_says_so(tmp_path):
    found = handout_mod.read_speaker_notes(tmp_path / "gone.pdf")
    assert "no such handout" in found.problem


def test_a_text_handout_has_no_notes_to_miss(tmp_path):
    text = tmp_path / "handout.txt"
    text.write_text("slide text", encoding="utf-8")
    found = handout_mod.read_speaker_notes(text)
    assert found.notes == [] and found.problem == ""


def test_a_broken_pdf_is_a_problem_not_a_crash(tmp_path):
    broken = tmp_path / "broken.pdf"
    broken.write_bytes(b"not a pdf at all")
    assert "cannot open" in handout_mod.read_speaker_notes(broken).problem


def test_missing_pymupdf_is_reported_with_the_install_command(no_pymupdf):
    found = handout_mod.read_speaker_notes(HANDOUT)
    assert found.notes == []
    assert "PyMuPDF is not installed" in found.problem
    assert "lecture2notes[handout]" in found.problem


# --- finding the handout -----------------------------------------------------


def test_the_default_handout_is_the_stem_pdf(lecture):
    json_path, note_path = lecture
    expected = json_path.with_name(STEM + ".pdf")
    assert handout_mod.resolve_handout(json_path) == expected
    assert handout_mod.resolve_handout(note_path) == expected


def test_no_stem_pdf_means_no_handout(tmp_path):
    assert handout_mod.resolve_handout(tmp_path / "x.json") is None


def test_an_explicit_handout_wins_even_when_missing(tmp_path):
    other = tmp_path / "elsewhere.pdf"
    assert handout_mod.resolve_handout(tmp_path / "x.json", other) == other


# --- citations and coverage --------------------------------------------------


@pytest.mark.parametrize("text, pages", [
    ("出處寫在講義備註 p.23。", {23}),
    ("見講義備註（p.26）。", {26}),
    ("兩處都有（講義備註 p.4、p.9）。", {4, 9}),
    ("p.10 備註稱 ARM 為另一回事。", {10}),
    ("講義備註 p.11–13 合起來看。", {11, 12, 13}),
    ("講義 p.5 寫的是投影片本身。", set()),  # no 「備註」: a slide citation
    ("備註欄位：step 3、group 2。", set()),  # a letter before the p is no page
    ("講義備註已讀（p.1–31），無需補充。", set()),  # a blanket range cites nothing
])
def test_cited_pages_reads_the_forms_writers_use(text, pages):
    assert handout_mod.cited_pages(text) == pages


def test_mentions_notes_recognises_the_source_names():
    assert handout_mod.mentions_notes("依簡報者備註")
    assert handout_mod.mentions_notes("the speaker notes say")
    assert not handout_mod.mentions_notes("依講義第 3 頁")


def test_coverage_counts_numbers_terms_and_han_pairs():
    notes = handout_mod.read_speaker_notes(HANDOUT).notes
    used = "最後被診斷為 Stage II-III 的比例是 4% 對 24%，不是 progression。"
    assert handout_mod.coverage(used, notes[0]) >= handout_mod.COVERAGE_THRESHOLD
    assert handout_mod.coverage("完全無關的內容", notes[0]) == 0
    assert handout_mod.coverage("淋巴水腫的評估包括周徑測量", notes[1]) > 0.35


def test_coverage_is_none_when_a_note_is_too_short_to_measure():
    short = handout_mod.SpeakerNote(3, "簡報者備註", "Part 1.")
    assert handout_mod.coverage("anything", short) is None


def test_uncovered_notes_skips_cited_and_drawn_on_pages():
    notes = handout_mod.read_speaker_notes(HANDOUT).notes
    text = "4% 對 24% 是最後診斷為 Stage II-III 的比例（講義備註 p.1）。"
    left = handout_mod.uncovered_notes(text, notes)
    assert [n.page for n, _ in left] == [3, 3]


# --- prompts -----------------------------------------------------------------


def test_the_prompt_block_quotes_every_note_with_page_and_label():
    lines = handout_mod.prompt_block(handout_mod.read_speaker_notes(HANDOUT))
    block = "\n".join(lines)
    assert "## 講義簡報者備註（handout_speaker_notes.pdf）" in block
    assert "3 則簡報者備註（2 頁）" in block
    assert "- p.1〔簡報者備註〕 4% vs 24% were finally diagnosed" in block
    assert "  Not progression to Stage II-III." in block  # continuation indented
    assert "- p.3〔Reviewer〕 Check the LYMPH-SCREEN trial figure." in block
    assert handout_mod.CITATION_FORM in block


def test_the_prompt_block_says_when_the_notes_were_not_read(no_pymupdf):
    block = "\n".join(handout_mod.prompt_block(handout_mod.read_speaker_notes(HANDOUT)))
    assert "沒有讀到備註" in block and "PyMuPDF" in block


def test_no_handout_adds_nothing_to_a_prompt():
    assert handout_mod.prompt_block(handout_mod.HandoutNotes()) == []


def test_expand_prompt_names_the_handout_and_quotes_its_notes(lecture):
    json_path, note_path = lecture
    found = handout_mod.read_speaker_notes(handout_mod.resolve_handout(json_path))
    text = guideline.expand_prompt(json_path, note_path, handout_notes=found)
    assert "4. 官方講義: %s（含簡報者備註，見下方）" % json_path.with_name(STEM + ".pdf") in text
    assert "p.1〔簡報者備註〕" in text
    assert text.index("講義簡報者備註") < text.index("## 撰寫規範")


def test_expand_prompt_without_a_handout_keeps_the_old_line(tmp_path):
    text = guideline.expand_prompt(tmp_path / "x.json")
    assert "4. 官方講義（若有，請一併讀入；講義優先序高於逐字稿）" in text
    assert "簡報者備註" not in text


def test_render_expand_prompt_cli_includes_the_notes(lecture, capsys):
    json_path, _ = lecture
    assert main(["render", str(json_path), "--expand-prompt"]) == exit_codes.OK
    assert "p.3〔Reviewer〕" in capsys.readouterr().out


def test_review_prompt_lists_unused_pages_and_quotes_the_notes(lecture, capsys):
    json_path, note_path = lecture
    _append(note_path, "4% 對 24% 是最後診斷為 Stage II-III 的比例（講義備註 p.1）。")
    assert main(["review-prompt", str(json_path)]) == exit_codes.OK
    out = capsys.readouterr().out
    candidates = out.split("### 講義簡報者備註")[1].split("## 講義簡報者備註")[0]
    assert "p.3〔簡報者備註〕" in candidates
    assert "p.1〔" not in candidates  # cited by page
    assert "- p.1〔簡報者備註〕 4% vs 24%" in out  # but still quoted in full


def test_review_prompt_handout_flag_points_at_another_file(lecture, tmp_path, capsys):
    json_path, _ = lecture
    json_path.with_name(STEM + ".pdf").unlink()
    other = tmp_path / "renamed handout.pdf"
    shutil.copyfile(HANDOUT, other)
    assert main(["review-prompt", str(json_path), "--handout", str(other)]) == exit_codes.OK
    assert "講義簡報者備註（renamed handout.pdf）" in capsys.readouterr().out


def test_review_prompt_without_pymupdf_warns_the_person_too(lecture, no_pymupdf, capsys):
    json_path, _ = lecture
    main(["review-prompt", str(json_path)])
    out = capsys.readouterr().out
    assert "[warn]" in out and "PyMuPDF is not installed" in out
    assert "備註沒讀到" in out


def test_review_candidates_without_a_gap_say_so():
    found = handout_mod.read_speaker_notes(HANDOUT)
    text = "講義備註 p.1、p.3 都讀過。"
    lines = review_mod.handout_candidates(text, found)
    assert any("每頁備註都有出處" in line for line in lines)


# --- check note --------------------------------------------------------------


def test_check_note_warns_when_the_note_never_cites_the_notes(lecture):
    json_path, note_path = lecture
    report = check.check_note_stage(json_path, note_path)
    found = _handout_findings(report)
    assert len(found) == 1
    assert found[0].severity == "warn"
    assert "speaker notes on 2 page(s) (p.1, p.3)" in found[0].message
    assert report.metrics["handout_note_pages"] == 2
    assert report.metrics["handout_note_pages_cited"] == 0
    assert report.exit_code() == exit_codes.WARN


def test_check_note_is_quiet_once_a_page_is_cited(lecture):
    json_path, note_path = lecture
    _append(note_path, "4% 對 24% 是最後診斷為 Stage II-III 的比例（講義備註 p.1）。")
    report = check.check_note_stage(json_path, note_path)
    assert _handout_findings(report) == []
    assert report.metrics["handout_note_pages_cited"] == 1


def test_an_acknowledgement_line_clears_the_warning_without_citing_pages(lecture):
    json_path, note_path = lecture
    _append(note_path, "- 講義備註已讀（p.1–3），無需補充")
    report = check.check_note_stage(json_path, note_path)
    assert _handout_findings(report) == []
    assert report.metrics["handout_note_pages_cited"] == 2  # p.1–3 is narrow


def test_a_wide_acknowledgement_counts_no_cited_page(lecture):
    json_path, note_path = lecture
    _append(note_path, "- 講義備註已讀（p.1–31），無需補充")
    report = check.check_note_stage(json_path, note_path)
    assert _handout_findings(report) == []
    assert report.metrics["handout_note_pages_cited"] == 0


def test_check_note_ignores_a_lecture_without_a_handout(lecture):
    json_path, note_path = lecture
    json_path.with_name(STEM + ".pdf").unlink()
    report = check.check_note_stage(json_path, note_path)
    assert _handout_findings(report) == []
    assert "handout_note_pages" not in report.metrics


def test_check_note_warns_when_the_handout_cannot_be_read(lecture, no_pymupdf):
    json_path, note_path = lecture
    found = _handout_findings(check.check_note_stage(json_path, note_path))
    assert len(found) == 1 and "PyMuPDF is not installed" in found[0].message


def test_check_note_cli_takes_a_handout_flag(lecture, tmp_path, capsys):
    json_path, note_path = lecture
    json_path.with_name(STEM + ".pdf").unlink()
    other = tmp_path / "other.pdf"
    shutil.copyfile(HANDOUT, other)
    code = main(["check", "note", str(json_path), "--note", str(note_path),
                 "--handout", str(other)])
    out = capsys.readouterr().out
    assert code == exit_codes.WARN
    assert "warn handout_notes other.pdf:" in out
    assert "note: handout_note_pages=2" in out


def test_check_all_passes_the_handout_through(lecture):
    json_path, _ = lecture
    reports = check.check_all(check.stem_path(json_path))
    note = [r for r in reports if r.stage == "note"][0]
    assert len(_handout_findings(note)) == 1


# --- bilingual glossary ------------------------------------------------------


@pytest.mark.skipif(shutil.which("pdftotext") is None, reason="needs pdftotext")
def test_bilingual_handout_text_includes_the_speaker_notes():
    from lecture2notes.engines import bilingual

    text, note = bilingual.handout_text(HANDOUT)
    assert "Slide 1" in text
    assert "LYMPH-SCREEN" in text
    assert "speaker notes on 2 pages" in note
