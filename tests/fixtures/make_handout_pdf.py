"""Rebuild ``handout_speaker_notes.pdf``, the speaker-note test handout.

Run from the repository root with PyMuPDF installed::

    python tests/fixtures/make_handout_pdf.py

The PDF is synthetic and is committed so the tests read a real file, the way
``l2n`` meets a handout PowerPoint exported. It imitates that export: each
presenter note is a text annotation titled 「簡報者備註」, with ``\\r`` for a
line break. Page 2 has no note. Page 3 adds what a reader must skip or keep:
an empty text annotation (skipped), a highlight (not a text annotation,
skipped) and a text annotation with another title (kept, title recorded).
"""

from pathlib import Path

import pymupdf

OUT = Path(__file__).with_name("handout_speaker_notes.pdf")

NOTE_P1 = "4% vs 24% were finally diagnosed as Stage II-III.\r\rNot progression to Stage II-III."
NOTE_P3 = "淋巴水腫的評估包括周徑測量與生物電阻抗分析，追蹤時要用同一種方法比較。"
REVIEWER_P3 = "Check the LYMPH-SCREEN trial figure."


def main() -> None:
    doc = pymupdf.open()
    for number in (1, 2, 3):
        page = doc.new_page(width=320, height=180)
        page.insert_text((20, 40), "Slide %d" % number, fontsize=18)
    doc[0].add_text_annot((1, 1), NOTE_P1).set_info(title="簡報者備註")
    page = doc[2]
    page.add_text_annot((1, 1), NOTE_P3).set_info(title="簡報者備註")
    page.add_text_annot((30, 1), "").set_info(title="簡報者備註")
    page.add_text_annot((60, 1), REVIEWER_P3).set_info(title="Reviewer")
    page.add_highlight_annot(pymupdf.Rect(20, 25, 100, 45))
    doc.save(str(OUT), garbage=4, deflate=True, no_new_id=True)
    print(OUT, OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main()
