"""Opt-in deterministic PII redaction for cells and page images.

Uses only the Python standard library, NumPy and OpenCV. Redaction is immutable:
`redact_cells` returns a new `CellPage` and `mask_image` returns a masked copy.
"""

from __future__ import annotations

import calendar
import dataclasses
import re
from collections.abc import Callable, Iterable, Mapping, Sequence

import cv2
import numpy as np

from htr_tables.cells import CellPage, ExtractedCell, Flag, Reading

_SWEDISH_PNR_RE = re.compile(r"(?<!\d)(?:(18|19|20))?(\d{2})(\d{2})(\d{2})([-+\s]?)(\d{4})(?!\d)")


def _luhn_valid(ten_digits: str) -> bool:
    """Return True when the 10-digit Swedish personal/coordination number passes Luhn."""
    total = 0
    for idx, ch in enumerate(ten_digits):
        val = (ord(ch) - 48) * (2 if idx % 2 == 0 else 1)
        total += val - 9 if val >= 10 else val
    return total % 10 == 0


def _valid_swedish_pnr(match: re.Match[str]) -> bool:
    century, yy_s, mm_s, dd_s, _sep, xxxx = match.groups()
    month = int(mm_s)
    if not 1 <= month <= 12:
        return False
    day = int(dd_s)
    # Coordination numbers (samordningsnummer) add 60 to the day of birth.
    real_day = day - 60 if day > 60 else day
    if real_day < 1:
        return False
    year = int(century + yy_s) if century else 2000 + int(yy_s)
    max_day = calendar.monthrange(year, month)[1]
    if real_day > max_day:
        return False
    return _luhn_valid(f"{yy_s}{mm_s}{dd_s}{xxxx}")


def _find_pnr_spans(text: str) -> list[tuple[int, int]]:
    return [m.span() for m in _SWEDISH_PNR_RE.finditer(text) if _valid_swedish_pnr(m)]


def _merge_spans(spans: Sequence[tuple[int, int]]) -> list[tuple[int, int]]:
    if not spans:
        return []
    ordered = sorted(spans)
    merged: list[tuple[int, int]] = [ordered[0]]
    for start, end in ordered[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def _apply_spans(text: str, spans: Sequence[tuple[int, int]], replacement: str) -> str:
    merged = _merge_spans(spans)
    parts: list[str] = []
    cursor = 0
    for start, end in merged:
        parts.append(text[cursor:start])
        parts.append(replacement)
        cursor = end
    parts.append(text[cursor:])
    return "".join(parts)


def _detect_spans(
    text: str,
    *,
    swedish_pnr: bool,
    compiled_patterns: tuple[re.Pattern[str], ...],
    detector: Callable[[str], Iterable[tuple[int, int]]] | None,
) -> list[tuple[int, int]]:
    if not text:
        return []
    spans: list[tuple[int, int]] = []
    if swedish_pnr:
        spans.extend(_find_pnr_spans(text))
    for pattern in compiled_patterns:
        for match in pattern.finditer(text):
            start, end = match.span()
            if start < end:
                spans.append((start, end))
    if detector is not None:
        length = len(text)
        for start, end in detector(text):
            if (
                type(start) is not int
                or type(end) is not int
                or start < 0
                or end > length
                or start > end
            ):
                raise ValueError(f"invalid detector span ({start!r}, {end!r}) for length {length}")
            if start < end:
                spans.append((start, end))
    return spans


def _sanitize_reading(reading: Reading, new_text: str) -> Reading:
    return dataclasses.replace(
        reading,
        text=new_text,
        normalized_date=None,
        date_status=None,
        date_layout=None,
    )


def _with_redacted_flag(flags: tuple[Flag, ...]) -> tuple[Flag, ...]:
    if "redacted" in flags:
        return flags
    return (*flags, "redacted")


def redact_cells(
    page: CellPage,
    *,
    columns: Iterable[int] | None = None,
    swedish_pnr: bool = False,
    patterns: Mapping[str, str | re.Pattern[str]] | None = None,
    detector: Callable[[str], Iterable[tuple[int, int]]] | None = None,
    replacement: str = "[MASKERAD]",
) -> CellPage:
    """Return a new `CellPage` with matching cells and PII spans redacted.

    - `columns`: zero-based column indices to redact unconditionally (even empty/unread cells).
    - `swedish_pnr`: redact Luhn-valid Swedish personnummer and samordningsnummer.
    - `patterns`: optional mapping of pattern names to regex strings or compiled patterns.
    - `detector`: optional callable returning `(start, end)` character spans to redact.
    - `replacement`: substitute string for redacted text or spans.

    When a cell is redacted, all readings (primary and alternatives), date normalisations and
    linked `registered` values on that cell are sanitised so no PII leaks to JSON, JSONL or XML.
    """
    if not isinstance(replacement, str):
        raise ValueError("replacement must be a string")
    col_set: frozenset[int] = frozenset()
    if columns is not None:
        raw_cols = list(columns)
        if any(type(c) is not int or c < 0 for c in raw_cols):
            raise ValueError("columns must contain non-negative integers")
        col_set = frozenset(raw_cols)
    compiled: tuple[re.Pattern[str], ...] = ()
    if patterns is not None:
        compiled = tuple(
            re.compile(pat) if isinstance(pat, str) else pat for pat in patterns.values()
        )

    new_cells: list[ExtractedCell] = []
    for cell in page.cells:
        if cell.col in col_set:
            sanitized_readings = tuple(_sanitize_reading(r, replacement) for r in cell.readings)
            new_cells.append(
                dataclasses.replace(
                    cell,
                    flags=_with_redacted_flag(cell.flags),
                    readings=sanitized_readings,
                    registered=(),
                )
            )
            continue

        reading_spans = [
            _detect_spans(
                r.text,
                swedish_pnr=swedish_pnr,
                compiled_patterns=compiled,
                detector=detector,
            )
            for r in cell.readings
        ]
        registered_hit = any(
            _detect_spans(
                rv.value,
                swedish_pnr=swedish_pnr,
                compiled_patterns=compiled,
                detector=detector,
            )
            for rv in cell.registered
        )

        if any(reading_spans) or registered_hit:
            # If any candidate or registered value on this cell contains PII, sanitise every
            # reading on the cell so OCR alternatives (e.g. with a broken check digit) cannot leak.
            sanitized = tuple(
                _sanitize_reading(
                    r,
                    _apply_spans(r.text, spans, replacement) if spans else replacement,
                )
                for r, spans in zip(cell.readings, reading_spans, strict=True)
            )
            new_cells.append(
                dataclasses.replace(
                    cell,
                    flags=_with_redacted_flag(cell.flags),
                    readings=sanitized,
                    registered=(),
                )
            )
        else:
            new_cells.append(cell)

    return dataclasses.replace(page, cells=tuple(new_cells))


def _expand_polygon(polygon: Sequence[tuple[float, float]], padding: int) -> np.ndarray:
    """Expand a convex polygon outward by `padding` pixels along edge normals."""
    pts = np.asarray(polygon, dtype=np.float64)
    if padding == 0:
        return pts
    n = len(pts)
    # Signed area in image coordinates (x right, y down): positive for clockwise polygons.
    shifted = np.roll(pts, -1, axis=0)
    signed_area = 0.5 * float(np.sum(pts[:, 0] * shifted[:, 1] - shifted[:, 0] * pts[:, 1]))
    orient = 1.0 if signed_area >= 0 else -1.0

    normals = np.zeros_like(pts)
    for i in range(n):
        edge = pts[(i + 1) % n] - pts[i]
        length = float(np.hypot(edge[0], edge[1]))
        if length > 0:
            # Outward unit normal for clockwise polygon in image coords is (ey, -ex) / |e|.
            normals[i] = orient * np.array([edge[1], -edge[0]], dtype=np.float64) / length

    expanded = np.empty_like(pts)
    for i in range(n):
        n_prev = normals[(i - 1) % n]
        n_curr = normals[i]
        denom = max(1.0 + float(np.dot(n_prev, n_curr)), 0.5)
        expanded[i] = pts[i] + padding * (n_prev + n_curr) / denom
    return expanded


def _normalize_fill_color(image: np.ndarray, color: int | Sequence[int]) -> int | tuple[int, ...]:
    if isinstance(color, bool):
        raise ValueError("color must be an integer or a per-channel integer sequence")
    if image.ndim == 2:
        if not isinstance(color, int):
            raise ValueError("greyscale image requires an integer color")
        return color
    channels = image.shape[2]
    if isinstance(color, int):
        return (color,) * channels
    values = tuple(color)
    if len(values) != channels or any(type(v) is not int for v in values):
        raise ValueError(f"expected {channels} integer color values")
    return values


def mask_image(
    image: np.ndarray,
    page: CellPage,
    *,
    padding: int = 4,
    color: int | Sequence[int] = 0,
) -> np.ndarray:
    """Return a copy of `image` with every `"redacted"` cell polygon filled with `color`.

    Polygons are expanded outward by `padding` pixels and clipped to image bounds.
    Supports both 2D greyscale `(H, W)` and 3-channel `(H, W, 3)` images.
    """
    if not isinstance(image, np.ndarray) or image.size == 0:
        raise ValueError("expected a non-empty image array")
    if image.ndim not in (2, 3) or (image.ndim == 3 and image.shape[2] != 3):
        raise ValueError("expected greyscale (H, W) or 3-channel (H, W, 3) image")
    if type(padding) is not int or padding < 0:
        raise ValueError("padding must be a non-negative integer")

    fill_color = _normalize_fill_color(image, color)
    out = image.copy()
    height, width = out.shape[:2]

    for cell in page.cells:
        if "redacted" not in cell.flags:
            continue
        expanded = _expand_polygon(cell.polygon, padding)
        expanded[:, 0] = np.clip(np.rint(expanded[:, 0]), 0, width - 1)
        expanded[:, 1] = np.clip(np.rint(expanded[:, 1]), 0, height - 1)
        pts = expanded.astype(np.int32).reshape((-1, 1, 2))
        cv2.fillPoly(out, [pts], fill_color)

    return out
