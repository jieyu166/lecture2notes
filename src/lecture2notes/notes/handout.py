"""Speaker notes stored in a handout PDF, and whether a note used them.

PowerPoint's "export to PDF" can keep the presenter's notes. It stores each
one as a PDF *text annotation* (the sticky-note kind, ``/Subtype /Text``) on
the page it belongs to; a Chinese PowerPoint titles them 「簡報者備註」. They
are not page text, so ``pdftotext`` and every other text extractor skip them,
and a note written from such a handout silently loses part of the
highest-ranked source. In one course five handouts of eight carried notes, and
one of them corrected a figure the slide alone stated ambiguously.

This module reads them (PyMuPDF, an optional dependency: ``pip install
lecture2notes[handout]``), prints them for the writer and the reviewer, and
answers the one question ``check note`` can answer mechanically: does the note
cite them at all. Whether a given page's note was used well is the reviewer's
judgement; :func:`uncovered_notes` only ranks the pages worth a look.

A missing PyMuPDF is never a silent skip -- that would recreate the bug this
module exists for. Every caller gets :attr:`HandoutNotes.problem` and is
expected to print it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Sequence, Set, Tuple

#: The title PowerPoint (zh-TW) gives a presenter note. Recorded, not required:
#: every text annotation with content is read, because other locales and other
#: exporters use other titles and a guessed list would drop them.
SPEAKER_NOTE_TITLE = "簡報者備註"

#: How a note names the source when it uses one. The tool prints this wording
#: in the prompts and the skill teaches it, so the check below has one form to
#: look for. ``p.N`` is the PDF page, the same number the prompts print.
CITATION_FORM = "講義備註 p.N"

#: The line a note carries when it read the speaker notes and used none.
ACK_FORM = "講義備註已讀（p.1–N），無需補充"

INSTALL_HINT = "pip install lecture2notes[handout]  (PyMuPDF)"


@dataclass(frozen=True)
class SpeakerNote:
    """One annotation: the 1-based PDF page, its title and its text."""

    page: int
    title: str
    text: str


@dataclass
class HandoutNotes:
    """What reading one handout found.

    ``problem`` is empty when the handout was read (with or without notes) or
    when there is no handout; otherwise it says why the notes are unknown.
    """

    path: Optional[Path] = None
    notes: List[SpeakerNote] = field(default_factory=list)
    problem: str = ""

    @property
    def pages(self) -> List[int]:
        return sorted({note.page for note in self.notes})


def resolve_handout(anchor: Path, handout: Optional[Path] = None) -> Optional[Path]:
    """The handout for a lecture: ``handout`` if given, else ``<stem>.pdf``.

    ``anchor`` is any of the lecture's files (JSON, SRT, note); the stem is the
    file name up to its first lecture suffix, the same rule ``check`` uses.
    A ``handout`` that does not exist is returned anyway so the caller can say
    so; a default that does not exist means "no handout", which is not an error.
    """
    if handout is not None:
        return Path(handout)
    anchor = Path(anchor)
    name = anchor.name
    for suffix in (".frames.json", ".frames_ocr.json", ".v4.md", ".json", ".srt", ".pdf"):
        if name.endswith(suffix):
            name = name[: -len(suffix)]
            break
    candidate = anchor.with_name(name + ".pdf")
    return candidate if candidate.is_file() else None


def clean_text(text: str) -> str:
    """PowerPoint writes ``\\r`` for a line break; normalise and trim."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.rstrip() for line in text.split("\n")]
    out: List[str] = []
    for line in lines:
        if not line and (not out or not out[-1]):
            continue
        out.append(line)
    return "\n".join(out).strip()


def _import_pymupdf():
    try:
        import pymupdf  # noqa: F401  (PyMuPDF >= 1.24)
        return pymupdf
    except ImportError:
        pass
    try:
        import fitz  # older PyMuPDF
        return fitz
    except ImportError:
        return None


def read_speaker_notes(handout: Optional[Path]) -> HandoutNotes:
    """Every text annotation with content in ``handout``, in page order."""
    if handout is None:
        return HandoutNotes()
    handout = Path(handout)
    result = HandoutNotes(path=handout)
    if not handout.is_file():
        result.problem = "%s: no such handout" % handout.name
        return result
    if handout.suffix.lower() != ".pdf":
        return result  # a text handout has no annotations to miss
    pymupdf = _import_pymupdf()
    if pymupdf is None:
        result.problem = (
            "%s: PyMuPDF is not installed, so the handout's speaker notes were "
            "not read; install: %s" % (handout.name, INSTALL_HINT)
        )
        return result
    try:
        document = pymupdf.open(str(handout))
    except Exception as exc:  # PyMuPDF raises its own types; any is "unreadable"
        result.problem = "%s: cannot open the PDF (%s)" % (handout.name, exc)
        return result
    try:
        for page in document:
            for annot in page.annots() or []:
                if annot.type[1] != "Text":
                    continue
                info = annot.info or {}
                text = clean_text(str(info.get("content") or ""))
                if not text:
                    continue
                result.notes.append(SpeakerNote(
                    page.number + 1, str(info.get("title") or ""), text,
                ))
    finally:
        document.close()
    return result


def notes_text(found: HandoutNotes) -> str:
    """All notes as plain text, for callers that only want the words."""
    return "\n\n".join(note.text for note in found.notes)


def label(note: SpeakerNote) -> str:
    """``p.11〔簡報者備註〕`` -- the page and what kind of source this is."""
    return "p.%d〔%s〕" % (note.page, note.title or SPEAKER_NOTE_TITLE)


def prompt_block(found: HandoutNotes, heading: str = "##") -> List[str]:
    """The handout lines a writer's or reviewer's brief prints.

    Self-contained on purpose: the brief may be pasted into a model that cannot
    open the PDF, so the notes are quoted in full rather than pointed at.
    """
    if found.path is None:
        return []
    out = ["%s 講義簡報者備註（%s）" % (heading, found.path.name), ""]
    if found.problem:
        out.extend(["- **沒有讀到備註**：%s" % found.problem,
                    "- 自己打開 PDF 檢查每頁的註解（PowerPoint 匯出的講者備註存成 text annotation，"
                    "pdftotext 讀不到）。", ""])
        return out
    if not found.notes:
        out.extend(["- 這份講義沒有簡報者備註。", ""])
        return out
    out.extend([
        "這份講義有 %d 則簡報者備註（%d 頁）。備註是講義的一部分，與投影片同級、優先於逐字稿；"
        "頁碼是 PDF 頁。" % (len(found.notes), len(found.pages)),
        "用到備註的內容時標出處「%s」；備註與投影片或口述不同時，數字以講義（含備註）為準，"
        "說法並列並標出處；寫著「未查證」「待確認」的備註不寫成事實。" % CITATION_FORM,
        "備註都只是重述投影片、沒有要補的，在 References 寫一行「%s」，"
        "讓 check 知道備註讀過了。" % ACK_FORM,
        "",
    ])
    for note in found.notes:
        body = note.text.replace("\n", "\n  ")
        out.append("- %s %s" % (label(note), body))
    out.append("")
    return out


#: A cited range wider than this counts no page: a blanket line such as
#: 「講義備註已讀（p.1–31），無需補充」 says the notes were read, not used.
MAX_CITED_RANGE = 5

#: ``p.11``, ``p11``, ``P. 11``, ``p.11–13``; a range counts every page in it.
#: Not after a letter, so "step 3" or "group 2" next to 「備註」 is not a page.
_PAGE = re.compile(r"(?<![A-Za-z])[pP]\.?\s*(\d{1,4})(?:\s*[-–~～]\s*(?:[pP]\.?\s*)?(\d{1,4}))?")
_NOTE_WORD = re.compile(r"備註")
#: How far around 「備註」 a page reference still belongs to it.
_BEFORE, _AFTER = 14, 40


def cited_pages(note_text: str) -> Set[int]:
    """Handout pages the note names next to the word 「備註」.

    Accepts the forms writers actually use: 「講義備註 p.23」, 「講義備註（p.26）」,
    「講義備註 p.4、p.9」 and 「p.10 備註」.
    """
    pages: Set[int] = set()
    for hit in _NOTE_WORD.finditer(note_text):
        window = note_text[max(0, hit.start() - _BEFORE): hit.end() + _AFTER]
        for match in _PAGE.finditer(window):
            first = int(match.group(1))
            last = int(match.group(2)) if match.group(2) else first
            if last < first:
                last = first
            if last - first > MAX_CITED_RANGE:
                continue  # 「已讀 p.1–31」 acknowledges, it does not cite
            pages.update(range(first, last + 1))
    return pages


def mentions_notes(note_text: str) -> bool:
    """Does the note name the speaker notes as a source anywhere?"""
    return bool(re.search(r"講義備註|簡報者備註|講者備註|speaker notes?", note_text, re.I))


_NUMBER = re.compile(r"\d+(?:\.\d+)?%?")
_LATIN = re.compile(r"[A-Za-z][A-Za-z\-]{2,}")
_HAN = re.compile(r"[\u4e00-\u9fff]+")
_STOP = frozenset(
    "this that with from they their there these those have been were will would "
    "which when where what into over than then also only more most such each about "
    "after before between because while other some very just your ours them here "
    "the and for are not can".split()
)


def _tokens(text: str) -> Tuple[Set[str], Set[str]]:
    """``(terms, bigrams)``: numbers and Latin terms, and Han character pairs."""
    terms = {n for n in _NUMBER.findall(text) if len(n.rstrip("%")) >= 2 or n.endswith("%")}
    terms |= {
        w.lower() for w in _LATIN.findall(text)
        if (len(w) >= 4 or w.isupper()) and w.lower() not in _STOP
    }
    bigrams: Set[str] = set()
    for run in _HAN.findall(text):
        bigrams |= {run[i:i + 2] for i in range(len(run) - 1)}
    return terms, bigrams


def coverage(note_text: str, note: SpeakerNote) -> Optional[float]:
    """How much of one speaker note's vocabulary the note contains, 0 to 1.

    The larger of two shares: numbers and Latin terms (needs at least 3), and
    Han character pairs (needs at least 6). ``None`` when the speaker note has
    too little of either to measure. A rough signal: a note that paraphrases
    in another language scores low, and an unrelated note on the same topic
    can score high. It ranks pages for a reviewer; it never fails a check.
    """
    note_terms, note_bigrams = _tokens(note_text)
    terms, bigrams = _tokens(note.text)
    scores = []
    if len(terms) >= 3:
        scores.append(len(terms & note_terms) / len(terms))
    if len(bigrams) >= 6:
        scores.append(len(bigrams & note_bigrams) / len(bigrams))
    return max(scores) if scores else None


#: Below this share a page's speaker note looks unused. Set from one course:
#: notes written with the speaker notes scored mostly 0.4 to 1.0, the same
#: speaker notes against an unrelated lecture's note mostly 0 to 0.35.
COVERAGE_THRESHOLD = 0.35


def uncovered_notes(
    note_text: str, notes: Sequence[SpeakerNote]
) -> List[Tuple[SpeakerNote, Optional[float]]]:
    """Speaker notes the note neither cites by page nor visibly draws on."""
    cited = cited_pages(note_text)
    out: List[Tuple[SpeakerNote, Optional[float]]] = []
    for note in notes:
        if note.page in cited:
            continue
        score = coverage(note_text, note)
        if score is None or score < COVERAGE_THRESHOLD:
            out.append((note, score))
    return out


def excerpt(text: str, width: int = 60) -> str:
    flat = " ".join(text.split())
    return flat if len(flat) <= width else flat[: width - 1] + "…"


__all__ = [
    "ACK_FORM",
    "CITATION_FORM",
    "MAX_CITED_RANGE",
    "COVERAGE_THRESHOLD",
    "HandoutNotes",
    "INSTALL_HINT",
    "SPEAKER_NOTE_TITLE",
    "SpeakerNote",
    "cited_pages",
    "clean_text",
    "coverage",
    "excerpt",
    "label",
    "mentions_notes",
    "notes_text",
    "prompt_block",
    "read_speaker_notes",
    "resolve_handout",
    "uncovered_notes",
]
