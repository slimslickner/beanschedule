"""autobean.narration-compatible posting narration extraction.

Beancount discards comments when parsing, so a posting written with an inline
``;; narration`` comment loses it unless the ``autobean.narration`` plugin runs.
The loaders that parse files in isolation (pending and schedules) use these
helpers to recover the comments and store them as ordinary ``narration``
metadata, which the rest of the pipeline already carries and renders.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from beancount.core import data

if TYPE_CHECKING:
    from collections.abc import Sequence

    from beancount.core.data import Directive

__all__ = ["apply_comment_narrations", "comment_narration"]

#: The minimum `;`-separated segments in a line carrying a ``;;`` narration.
_NARRATION_SEGMENTS = 3


def comment_narration(line: str) -> str | None:
    """Return the narration encoded in an autobean.narration comment.

    Mirrors ``autobean.narration.comments.extract_from_line``: the line is split
    on ``;`` and a narration is present only when the second segment is empty,
    i.e. the comment starts with a literal ``;;``. The narration ends at the
    next ``;``.

    Args:
        line: The source line.

    Returns:
        The trimmed narration, or ``None`` when the line has no narration comment.
    """
    parts = line.strip().split(";")
    if len(parts) < _NARRATION_SEGMENTS or parts[1]:
        return None
    return parts[2].strip() or None


def apply_comment_narrations(
    entries: Sequence[Directive],
    lines: Sequence[str],
    *,
    filename: str | None = None,
) -> list[Directive]:
    """Populate posting narration metadata from inline ``;;`` comments.

    Existing ``narration`` metadata is never overwritten, matching the
    ``autobean.narration`` plugin's precedence.

    Args:
        entries: The parsed entries.
        lines: The source file's lines, without line endings.
        filename: When given, only entries parsed from this file are considered.

    Returns:
        The entries, with comment narrations added to their postings.
    """
    updated: list[Directive] = []
    for entry in entries:
        if not isinstance(entry, data.Transaction):
            updated.append(entry)
            continue
        if filename is not None and (entry.meta or {}).get("filename") != filename:
            updated.append(entry)
            continue
        postings = list(entry.postings)
        changed = False
        for index, posting in enumerate(postings):
            meta = posting.meta or {}
            if meta.get("narration") is not None:
                continue
            lineno = meta.get("lineno")
            if not isinstance(lineno, int) or not 1 <= lineno <= len(lines):
                continue
            narration = comment_narration(lines[lineno - 1])
            if narration is None:
                continue
            postings[index] = posting._replace(meta={**meta, "narration": narration})
            changed = True
        updated.append(entry._replace(postings=postings) if changed else entry)
    return updated
