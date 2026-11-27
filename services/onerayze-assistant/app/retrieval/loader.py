"""Reads the corpus .md files and cuts them into chunks, one chunk per numbered section.

Example: SOP-MFG-014_v3.0.md gives chunks for section "4.1" (Gowning order), "4.2", ...
Each chunk is a plain dict, see make_chunk() for the keys.
"""
from pathlib import Path

# Skipped because it only lists old edits and would match many questions by accident.
SKIPPED_SECTION_TITLE = "Revision History"


def read_front_matter(lines: list[str]) -> dict:
    """Read the 'key: value' lines between the two '---' lines at the top of a file."""
    meta = {}
    if not lines or lines[0].strip() != "---":
        return meta
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" not in line:
            continue
        # split only on the first colon, titles may contain more colons
        key, value = line.split(":", 1)
        # versions are written like "3.0" with quotes, we want the bare text
        meta[key.strip()] = value.strip().strip('"')
    return meta


def parse_heading(line: str) -> tuple:
    """Return (section_number, title) for '## 4. Procedure' or '### 4.2 Hand hygiene'.

    Returns (None, None) for any other line. The number has no trailing dot.
    """
    if not (line.startswith("## ") or line.startswith("### ")):
        return None, None
    words = line.lstrip("#").strip().split(" ", 1)
    number = words[0].rstrip(".")
    # a numbered heading starts with a digit; "## Notes" does not count
    if not number[:1].isdigit():
        return None, None
    title = ""
    if len(words) > 1:
        title = words[1].strip()
    return number, title


def make_chunk(meta: dict, number: str, title: str, body_lines: list[str]) -> dict:
    """Build one chunk dict from the document facts plus one section."""
    return {
        "doc_id": meta.get("doc_id", ""),
        "title": meta.get("title", ""),
        "version": meta.get("version", ""),
        "status": meta.get("status", ""),
        "classification": meta.get("classification", ""),
        "section": number,
        "section_title": title,
        "text": "\n".join(body_lines).strip(),
    }


def load_file(path: Path) -> list[dict]:
    """Cut one corpus file into chunks."""
    return chunk_document(path.read_text(encoding="utf-8"))


def chunk_document(markdown_text: str) -> list[dict]:
    """Cut one document's Markdown text into chunks, one per numbered section.

    Separate from load_file() so the ingest endpoint can chunk a new document
    that arrives in a request, not from a file on disk.
    """
    lines = markdown_text.splitlines()
    meta = read_front_matter(lines)
    chunks = []
    number = None
    title = ""
    body_lines = []
    for line in lines:
        is_heading = line.startswith("#")
        if not is_heading:
            body_lines.append(line)
            continue
        # any heading (even "# Title") ends the previous section
        add_if_useful(chunks, meta, number, title, body_lines)
        number, title = parse_heading(line)
        body_lines = []
    add_if_useful(chunks, meta, number, title, body_lines)
    return chunks


def add_if_useful(chunks: list, meta: dict, number: str, title: str, body_lines: list) -> None:
    """Add the finished section to chunks unless it is skipped or has no body."""
    if number is None:
        return
    if title == SKIPPED_SECTION_TITLE:
        return
    chunk = make_chunk(meta, number, title, body_lines)
    # e.g. "## 4. Procedure" directly followed by "### 4.1" has nothing to search
    if chunk["text"] == "":
        return
    chunks.append(chunk)


def load_chunks(corpus_dir: Path) -> list[dict]:
    """Load every .md file in corpus_dir. Sorted so results are the same on every run."""
    chunks = []
    for path in sorted(Path(corpus_dir).glob("*.md")):
        chunks.extend(load_file(path))
    return chunks
