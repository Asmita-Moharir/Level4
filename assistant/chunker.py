"""Heading-aware Markdown chunker for the employee handbook."""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class SectionChunk:
    section_id: str        # e.g., "4.2" or "B.1"
    section_title: str     # e.g., "4.2 Earned leave"
    chapter: str           # e.g., "Chapter 4: Leave Policy"
    content: str           # Full text of the section
    is_superseded: bool    # True if under Appendix A (old policies)


SECTION_HEADER_RE = re.compile(r"^(#{1,4})\s+((?:[A-Z]\.\d+|\d+\.\d+)\b.*)$")
CHAPTER_HEADER_RE = re.compile(r"^#\s+(.*)$")


def parse_handbook(markdown_text: str) -> list[SectionChunk]:
    """Split handbook Markdown by section headings while keeping tables and subsections intact."""
    chunks: list[SectionChunk] = []
    current_chapter = ""
    current_sec_id = ""
    current_sec_title = ""
    buffer: list[str] = []

    def flush() -> None:
        if current_sec_title and buffer:
            body = "\n".join(buffer).strip()
            is_old = (
                current_sec_id.startswith("A.")
                or "appendix a" in current_chapter.lower()
                or "superseded" in current_chapter.lower()
                or "superseded" in current_sec_title.lower()
            )
            chunks.append(
                SectionChunk(
                    section_id=current_sec_id,
                    section_title=current_sec_title,
                    chapter=current_chapter,
                    content=body,
                    is_superseded=is_old,
                )
            )

    for line in markdown_text.splitlines():
        sec_match = SECTION_HEADER_RE.match(line.strip())
        if sec_match:
            flush()
            buffer = []
            full_title = sec_match.group(2).strip()
            id_match = re.match(r"^([A-Z]\.\d+|\d+\.\d+)", full_title)
            current_sec_id = id_match.group(1) if id_match else full_title.split()[0]
            current_sec_title = full_title
            continue

        chap_match = CHAPTER_HEADER_RE.match(line.strip())
        if chap_match and not sec_match:
            flush()
            buffer = []
            current_sec_id = ""
            current_sec_title = ""
            current_chapter = chap_match.group(1).strip()
            continue

        if current_sec_title:
            buffer.append(line)

    flush()
    return chunks