"""Opt-in deterministic personal data detection and redaction for cells and page images.

Uses only the Python standard library, NumPy and OpenCV. Redaction is immutable:
`redact` / `redact_cells` return a new `CellPage` and `mask_image` returns a masked copy.

This module is a technical privacy safeguard, not guaranteed anonymisation or GDPR compliance.
"""

from __future__ import annotations

import calendar
import dataclasses
import hashlib
import json
import math
import re
import uuid
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import cv2
import numpy as np

from htr_tables.cells import CellPage, ExtractedCell, Flag, Grid, Provenance, Reading
from htr_tables.files import atomic, file_hash
from htr_tables.page2013 import Cell

RedactionMode = Literal["standard", "conservative"]
SuspectedAction = Literal["redact_and_review", "review_only"]
DetectorCallback = Callable[[str], Iterable[tuple[int, int]]]

# --- Compiled patterns for lightweight deterministic detectors -----------------------------------

_SWEDISH_PNR_STANDARD_RE = re.compile(
    r"(?<!\d)(?:(18|19|20))?(\d{2})(\d{2})(\d{2})(?:\s*([-+])\s*|(\s?))(\d{4})(?!\d)"
)
# Bounded OCR/HTR confusion class: O/o->0, I/l->1, S/s->5, B->8.
_OCR_MAP = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1", "S": "5", "s": "5", "B": "8"})
_D = r"[0-9OoIlSsB]"
_SWEDISH_PNR_OCR_SEP_RE = re.compile(
    rf"(?<![A-Za-z0-9])({_D}{{6,8}}|{_D}{{2,4}}\s+{_D}{{2}}\s+{_D}{{2}})\s*([-+])\s*({_D}{{4}})(?![A-Za-z0-9])"
)
_SWEDISH_PNR_OCR_NOSEP_RE = re.compile(
    rf"(?<![A-Za-z0-9])({_D}{{6,8}})(\s?)({_D}{{4}})(?![A-Za-z0-9])"
)
_PNR_CONTEXT_RE = re.compile(r"(?i)\b(?:pnr|personnr|personnummer|samordn\w*)\b")

_EMAIL_RE = re.compile(
    r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![A-Za-z0-9.-])"
)
_PHONE_INTL_RE = re.compile(
    r"(?<![\d/])(?:\+|00)[1-9]\d{0,2}(?:[\s.-]?\(0\)|[\s.-]?\d){7,14}(?!\d)"
)
_PHONE_SE_RE = re.compile(
    r"(?<![\d/.])0(?:7[02369]|[1-689]\d{0,2})[\s-]?\d{2,3}(?:[\s-]?\d{2}){1,3}(?!\d)"
)
_IBAN_RE = re.compile(
    r"(?<![A-Za-z0-9])([A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){2,7}(?: ?[A-Z0-9]{1,4})?)(?![A-Za-z0-9])"
)
# Official ISO 13616 lengths for common European countries (others fall back to 15..34).
_IBAN_LENGTHS: dict[str, int] = {
    "AT": 20,
    "BE": 16,
    "CH": 21,
    "DE": 22,
    "DK": 18,
    "EE": 20,
    "ES": 24,
    "FI": 18,
    "FR": 27,
    "GB": 22,
    "IE": 22,
    "IS": 26,
    "IT": 27,
    "LT": 20,
    "LV": 21,
    "NL": 18,
    "NO": 15,
    "PL": 28,
    "SE": 24,
}
_POSTAL_PREFIX_RE = re.compile(
    r"(?:(?<![A-Za-z0-9])SE-|(?i:\b(?:postnr\.?|postnummer)\s*:?\s*))([1-9]\d{2}\s?\d{2})(?!\d)"
)
_POSTAL_LOCALITY_RE = re.compile(r"(?<!\d)([1-9]\d{2}\s\d{2})(?=\s+[A-ZÅÄÖ][a-zåäö]{2,}\b)")
_DOB_CONTEXT_RE = re.compile(
    r"(?i)\b(?:född|födelsedatum|dob|born|f\.)\s*:?\s*"
    r"(?:\d{4}[-/.]\d{1,2}[-/.]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}"
    r"|\d{4}\s+[A-Za-zÅÄÖåäö]{3,9}\.?\s+\d{1,2}|\d{1,2}/\d{1,2}\s+\d{2,4})"
)

_MAX_OCR_SUBS = 2


@dataclass(frozen=True)
class _Detection:
    start: int
    end: int
    category: str
    suspected: bool = False


# --- Public policy, report and result records ----------------------------------------------------


@dataclass(frozen=True)
class RedactionPolicy:
    """Reusable, validated, serialisable personal data redaction policy."""

    columns: tuple[int, ...] = ()
    table_columns: tuple[tuple[int, tuple[int, ...]], ...] = ()
    swedish_pnr: bool = False
    email: bool = False
    phone: bool = False
    iban: bool = False
    postal_code: bool = False
    date_of_birth: bool = False
    patterns: tuple[tuple[str, str], ...] = ()
    mode: RedactionMode = "standard"
    action_on_suspected: SuspectedAction = "redact_and_review"
    replacement: str = "[MASKERAD]"
    mask_padding: int = 4
    mask_expand_factor: float = 0.0
    mask_color: int | tuple[int, ...] = 0
    policy_version: str = "1.0"

    def __init__(
        self,
        *,
        columns: Iterable[int] | None = None,
        table_columns: Mapping[int, Iterable[int]]
        | Sequence[tuple[int, Iterable[int]]]
        | None = None,
        swedish_pnr: bool = False,
        email: bool = False,
        phone: bool = False,
        iban: bool = False,
        postal_code: bool = False,
        date_of_birth: bool = False,
        patterns: Mapping[str, str | re.Pattern[str]]
        | Sequence[tuple[str, str | re.Pattern[str]]]
        | None = None,
        mode: RedactionMode = "standard",
        action_on_suspected: SuspectedAction = "redact_and_review",
        replacement: str = "[MASKERAD]",
        mask_padding: int = 4,
        mask_expand_factor: float = 0.0,
        mask_color: int | Sequence[int] = 0,
        policy_version: str = "1.0",
    ) -> None:
        norm_cols = _normalize_columns(columns)
        norm_table_cols = _normalize_table_columns(table_columns)
        norm_patterns = _normalize_patterns(patterns)
        for flag_name, flag_val in (
            ("swedish_pnr", swedish_pnr),
            ("email", email),
            ("phone", phone),
            ("iban", iban),
            ("postal_code", postal_code),
            ("date_of_birth", date_of_birth),
        ):
            if not isinstance(flag_val, bool):
                raise ValueError(f"{flag_name} must be a boolean")
        if mode not in ("standard", "conservative"):
            raise ValueError(f"unknown redaction mode: {mode!r}")
        if action_on_suspected not in ("redact_and_review", "review_only"):
            raise ValueError(f"unknown action_on_suspected: {action_on_suspected!r}")
        if not isinstance(replacement, str):
            raise ValueError("replacement must be a string")
        if type(mask_padding) is not int or mask_padding < 0:
            raise ValueError("mask_padding must be a non-negative integer")
        if (
            type(mask_expand_factor) not in (int, float)
            or not math.isfinite(mask_expand_factor)
            or mask_expand_factor < 0
        ):
            raise ValueError("mask_expand_factor must be a finite non-negative number")
        if isinstance(mask_color, bool):
            raise ValueError("mask_color must be an integer or sequence of integers")
        norm_color: int | tuple[int, ...]
        if isinstance(mask_color, int):
            norm_color = mask_color
        else:
            vals = tuple(mask_color)
            if not vals or any(type(v) is not int for v in vals):
                raise ValueError("mask_color sequence must contain integers")
            norm_color = vals
        if not isinstance(policy_version, str) or not policy_version.strip():
            raise ValueError("policy_version must be a non-empty string")

        object.__setattr__(self, "columns", norm_cols)
        object.__setattr__(self, "table_columns", norm_table_cols)
        object.__setattr__(self, "swedish_pnr", swedish_pnr)
        object.__setattr__(self, "email", email)
        object.__setattr__(self, "phone", phone)
        object.__setattr__(self, "iban", iban)
        object.__setattr__(self, "postal_code", postal_code)
        object.__setattr__(self, "date_of_birth", date_of_birth)
        object.__setattr__(self, "patterns", norm_patterns)
        object.__setattr__(self, "mode", mode)
        object.__setattr__(self, "action_on_suspected", action_on_suspected)
        object.__setattr__(self, "replacement", replacement)
        object.__setattr__(self, "mask_padding", mask_padding)
        object.__setattr__(self, "mask_expand_factor", float(mask_expand_factor))
        object.__setattr__(self, "mask_color", norm_color)
        object.__setattr__(self, "policy_version", policy_version)

    def columns_for_table(self, table: int) -> frozenset[int]:
        selected = set(self.columns)
        for tbl_idx, cols in self.table_columns:
            if tbl_idx == table:
                selected.update(cols)
        return frozenset(selected)

    def to_dict(self) -> dict[str, Any]:
        return {
            "columns": list(self.columns),
            "table_columns": {str(t): list(cols) for t, cols in self.table_columns},
            "swedish_pnr": self.swedish_pnr,
            "email": self.email,
            "phone": self.phone,
            "iban": self.iban,
            "postal_code": self.postal_code,
            "date_of_birth": self.date_of_birth,
            "patterns": dict(self.patterns),
            "mode": self.mode,
            "action_on_suspected": self.action_on_suspected,
            "replacement": self.replacement,
            "mask_padding": self.mask_padding,
            "mask_expand_factor": self.mask_expand_factor,
            "mask_color": list(self.mask_color)
            if isinstance(self.mask_color, tuple)
            else self.mask_color,
            "policy_version": self.policy_version,
        }

    def fingerprint(self) -> str:
        raw = json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False, allow_nan=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> RedactionPolicy:
        if not isinstance(data, Mapping):
            raise ValueError("policy data must be a mapping")
        allowed = {
            "columns",
            "table_columns",
            "swedish_pnr",
            "email",
            "phone",
            "iban",
            "postal_code",
            "date_of_birth",
            "patterns",
            "mode",
            "action_on_suspected",
            "replacement",
            "mask_padding",
            "mask_expand_factor",
            "mask_color",
            "policy_version",
        }
        unknown = set(data) - allowed
        if unknown:
            raise ValueError(f"unknown policy fields: {sorted(unknown)}")
        kwargs = dict(data)
        if "table_columns" in kwargs and kwargs["table_columns"] is not None:
            raw_tc = kwargs["table_columns"]
            if not isinstance(raw_tc, Mapping):
                raise ValueError("table_columns must be a mapping")
            try:
                kwargs["table_columns"] = {int(k): v for k, v in raw_tc.items()}
            except (TypeError, ValueError) as exc:
                raise ValueError("table_columns keys must be integers") from exc
        return cls(**kwargs)

    @classmethod
    def from_json(cls, source: str | Path) -> RedactionPolicy:
        text = Path(source).read_text(encoding="utf-8") if isinstance(source, Path) else source
        data = json.loads(text)
        return cls.from_dict(data)


@dataclass(frozen=True)
class ReviewItem:
    """Internal review entry for one cell. Contains coordinates and reason codes, never raw text."""

    cell_id: str
    table: int
    row: int
    col: int
    reasons: tuple[str, ...]
    redacted: bool


@dataclass(frozen=True)
class RedactionReport:
    """Aggregate redaction report suitable for logging or sharing. Never includes PII or paths."""

    cells_processed: int
    cells_redacted: int
    cells_requiring_review: int
    unread_cells_redacted: int
    validated_detections: int
    suspected_detections: int
    detections: Mapping[str, int]
    policy_version: str
    policy_fingerprint: str
    mode: RedactionMode
    image_masked: bool = False
    image_identity_verified: bool = False
    failures: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "cells_processed": self.cells_processed,
            "cells_redacted": self.cells_redacted,
            "cells_requiring_review": self.cells_requiring_review,
            "unread_cells_redacted": self.unread_cells_redacted,
            "validated_detections": self.validated_detections,
            "suspected_detections": self.suspected_detections,
            "detections": dict(self.detections),
            "policy_version": self.policy_version,
            "policy_fingerprint": self.policy_fingerprint,
            "mode": self.mode,
            "image_masked": self.image_masked,
            "image_identity_verified": self.image_identity_verified,
            "failures": list(self.failures),
        }


@dataclass(frozen=True)
class RedactionResult:
    """Output of `redact()`: new page, safe aggregate report, internal review queue and mask."""

    page: CellPage
    report: RedactionReport
    review_items: tuple[ReviewItem, ...] = ()
    masked_image: np.ndarray | None = None


# --- Normalisation & validation helpers ----------------------------------------------------------


def _normalize_columns(columns: Iterable[int] | None) -> tuple[int, ...]:
    if columns is None:
        return ()
    raw = list(columns)
    if any(type(c) is not int or c < 0 for c in raw):
        raise ValueError("columns must contain non-negative integers")
    return tuple(sorted(set(raw)))


def _normalize_table_columns(
    table_columns: Mapping[int, Iterable[int]] | Sequence[tuple[int, Iterable[int]]] | None,
) -> tuple[tuple[int, tuple[int, ...]], ...]:
    if table_columns is None:
        return ()
    items = table_columns.items() if isinstance(table_columns, Mapping) else table_columns
    merged: dict[int, set[int]] = {}
    for table_idx, cols in items:
        if type(table_idx) is not int or table_idx < 0:
            raise ValueError("table indices must be non-negative integers")
        merged.setdefault(table_idx, set()).update(_normalize_columns(cols))
    return tuple((t, tuple(sorted(cols))) for t, cols in sorted(merged.items()) if cols)


def _normalize_patterns(
    patterns: Mapping[str, str | re.Pattern[str]]
    | Sequence[tuple[str, str | re.Pattern[str]]]
    | None,
) -> tuple[tuple[str, str], ...]:
    if patterns is None:
        return ()
    items = patterns.items() if isinstance(patterns, Mapping) else patterns
    result: list[tuple[str, str]] = []
    seen: set[str] = set()
    for name, pat in items:
        if not isinstance(name, str) or not name.strip():
            raise ValueError("pattern names must be non-empty strings")
        if name in seen:
            raise ValueError(f"duplicate pattern name: {name!r}")
        seen.add(name)
        pat_str = pat.pattern if isinstance(pat, re.Pattern) else pat
        if not isinstance(pat_str, str):
            raise ValueError(f"pattern {name!r} must be a regex string or compiled Pattern")
        try:
            re.compile(pat_str)
        except re.error as exc:
            raise ValueError(f"invalid regex for pattern {name!r}") from exc
        result.append((name, pat_str))
    return tuple(result)


# --- Individual deterministic detectors ----------------------------------------------------------


def _luhn_valid(ten_digits: str) -> bool:
    """Return True when the 10-digit Swedish personal/coordination number passes Luhn."""
    total = 0
    for idx, ch in enumerate(ten_digits):
        val = (ord(ch) - 48) * (2 if idx % 2 == 0 else 1)
        total += val - 9 if val >= 10 else val
    return total % 10 == 0


def _check_pnr_date(century: str | None, yy_s: str, mm_s: str, dd_s: str) -> tuple[bool, bool]:
    """Return `(is_valid_date, is_coordination_number)` for Swedish PNR/samordningsnummer."""
    month = int(mm_s)
    if not 1 <= month <= 12:
        return False, False
    day = int(dd_s)
    is_coord = day > 60
    real_day = day - 60 if is_coord else day
    if real_day < 1 or real_day > 31:
        return False, False
    year = int(century + yy_s) if century else 2000 + int(yy_s)
    max_day = calendar.monthrange(year, month)[1]
    if real_day > max_day:
        return False, False
    return True, is_coord


def _find_swedish_pnr(text: str, *, mode: RedactionMode) -> list[_Detection]:
    detections: list[_Detection] = []
    covered: list[tuple[int, int]] = []

    for m in _SWEDISH_PNR_STANDARD_RE.finditer(text):
        century, yy_s, mm_s, dd_s, _sep, _space, xxxx = m.groups()
        ok, is_coord = _check_pnr_date(century, yy_s, mm_s, dd_s)
        if ok and _luhn_valid(f"{yy_s}{mm_s}{dd_s}{xxxx}"):
            start, end = m.span()
            covered.append((start, end))
            detections.append(
                _Detection(
                    start,
                    end,
                    "coordination_number" if is_coord else "personal_number",
                    suspected=False,
                )
            )

    if mode != "conservative":
        return detections

    def _overlaps_covered(start: int, end: int) -> bool:
        return any(not (end <= cs or start >= ce) for cs, ce in covered)

    def _inspect_ocr_candidate(
        start: int, end: int, raw_date: str, raw_suffix: str, *, explicit_sep: bool
    ) -> None:
        if _overlaps_covered(start, end):
            return
        compact_date = re.sub(r"\s+", "", raw_date)
        if len(compact_date) not in (6, 8):
            return
        combined = compact_date + raw_suffix
        ocr_subs = sum(not ch.isdigit() for ch in combined)
        if ocr_subs > _MAX_OCR_SUBS:
            return
        norm = combined.translate(_OCR_MAP)
        if not norm.isdigit():
            return
        if len(compact_date) == 8:
            century = norm[:2]
            if century not in ("18", "19", "20"):
                return
            yy_s, mm_s, dd_s, xxxx = norm[2:4], norm[4:6], norm[6:8], norm[8:12]
        else:
            century = None
            yy_s, mm_s, dd_s, xxxx = norm[0:2], norm[2:4], norm[4:6], norm[6:10]
        ok, is_coord = _check_pnr_date(century, yy_s, mm_s, dd_s)
        if not ok:
            return
        luhn_ok = _luhn_valid(f"{yy_s}{mm_s}{dd_s}{xxxx}")
        if explicit_sep:
            # Explicit '-' or '+' separator with valid calendar date: flag even if Luhn failed.
            if not luhn_ok or ocr_subs > 0 or (" " in raw_date):
                covered.append((start, end))
                detections.append(
                    _Detection(
                        start,
                        end,
                        "suspected_coordination_number"
                        if is_coord
                        else "suspected_personal_number",
                        suspected=True,
                    )
                )
        else:
            # Without '-'/'+' separator: require either Luhn-valid after OCR mapping,
            # or explicit PNR context keyword immediately preceding the candidate.
            prefix = text[max(0, start - 24) : start]
            has_context = bool(_PNR_CONTEXT_RE.search(prefix))
            if (luhn_ok and ocr_subs > 0) or (has_context and not luhn_ok):
                covered.append((start, end))
                detections.append(
                    _Detection(
                        start,
                        end,
                        "suspected_coordination_number"
                        if is_coord
                        else "suspected_personal_number",
                        suspected=True,
                    )
                )

    for m in _SWEDISH_PNR_OCR_SEP_RE.finditer(text):
        _inspect_ocr_candidate(m.start(), m.end(), m.group(1), m.group(3), explicit_sep=True)
    for m in _SWEDISH_PNR_OCR_NOSEP_RE.finditer(text):
        _inspect_ocr_candidate(m.start(), m.end(), m.group(1), m.group(3), explicit_sep=False)

    return detections


def _find_emails(text: str) -> list[_Detection]:
    return [_Detection(m.start(), m.end(), "email") for m in _EMAIL_RE.finditer(text)]


def _find_phones(text: str) -> list[_Detection]:
    found: list[_Detection] = []
    seen: list[tuple[int, int]] = []
    for m in _PHONE_INTL_RE.finditer(text):
        raw = m.group(0)
        digits = re.sub(r"\D", "", raw.replace("(0)", ""))
        if digits.startswith("00"):
            digits = digits[2:]
        if 8 <= len(digits) <= 15:
            seen.append(m.span())
            found.append(_Detection(m.start(), m.end(), "phone"))
    for m in _PHONE_SE_RE.finditer(text):
        start, end = m.span()
        if any(not (end <= s or start >= e) for s, e in seen):
            continue
        raw = m.group(0)
        digits = re.sub(r"\D", "", raw)
        min_len = 7 if digits.startswith("08") else 8
        if not (min_len <= len(digits) <= 10):
            continue
        # Avoid matching historical date-like "08-1844" or "07-1900".
        if re.fullmatch(r"0\d-(?:17|18|19|20)\d{2}", raw):
            continue
        seen.append((start, end))
        found.append(_Detection(start, end, "phone"))
    return found


def _valid_iban(compact: str) -> bool:
    country = compact[:2]
    expected_len = _IBAN_LENGTHS.get(country)
    if expected_len is not None:
        if len(compact) != expected_len:
            return False
    elif not 15 <= len(compact) <= 34:
        return False
    rearranged = compact[4:] + compact[:4]
    expanded = "".join(str(ord(ch) - 55) if ch.isalpha() else ch for ch in rearranged)
    return int(expanded) % 97 == 1


def _find_ibans(text: str) -> list[_Detection]:
    found: list[_Detection] = []
    for m in _IBAN_RE.finditer(text):
        compact = m.group(1).replace(" ", "")
        if _valid_iban(compact):
            found.append(_Detection(m.start(1), m.end(1), "iban"))
    return found


def _find_postal_codes(text: str) -> list[_Detection]:
    found: list[_Detection] = []
    seen: set[tuple[int, int]] = set()
    for regex in (_POSTAL_PREFIX_RE, _POSTAL_LOCALITY_RE):
        for m in regex.finditer(text):
            span = (m.start(1), m.end(1))
            if span not in seen:
                seen.add(span)
                found.append(_Detection(span[0], span[1], "postal_code"))
    return found


def _find_dob(text: str) -> list[_Detection]:
    return [_Detection(m.start(), m.end(), "date_of_birth") for m in _DOB_CONTEXT_RE.finditer(text)]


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


def _detect_in_text(
    text: str,
    *,
    policy: RedactionPolicy,
    compiled_patterns: tuple[tuple[str, re.Pattern[str]], ...],
    detector: DetectorCallback | None,
) -> list[_Detection]:
    if not text:
        return []
    found: list[_Detection] = []
    if policy.swedish_pnr:
        found.extend(_find_swedish_pnr(text, mode=policy.mode))
    if policy.email:
        found.extend(_find_emails(text))
    if policy.phone:
        found.extend(_find_phones(text))
    if policy.iban:
        found.extend(_find_ibans(text))
    if policy.postal_code:
        found.extend(_find_postal_codes(text))
    if policy.date_of_birth:
        found.extend(_find_dob(text))
    for name, pattern in compiled_patterns:
        for match in pattern.finditer(text):
            start, end = match.span()
            if start < end:
                found.append(_Detection(start, end, f"pattern:{name}"))
    if detector is not None:
        length = len(text)
        try:
            raw_spans = list(detector(text))
        except Exception as exc:
            # Never echo cell text or potentially sensitive detector internals in errors.
            raise RuntimeError(
                f"external redaction detector failed ({type(exc).__name__})"
            ) from None
        for span in raw_spans:
            if not isinstance(span, tuple | list) or len(span) != 2:
                raise ValueError("invalid detector span: expected (start, end) pair")
            start, end = span
            if (
                type(start) is not int
                or type(end) is not int
                or start < 0
                or end > length
                or start > end
            ):
                raise ValueError(f"invalid detector span ({start!r}, {end!r}) for length {length}")
            if start < end:
                found.append(_Detection(start, end, "external_detector"))
    return found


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


def _intersects_columns(col: int, col_span: int, col_set: frozenset[int]) -> bool:
    """Return True if `[col, col + col_span)` intersects any selected column."""
    if not col_set:
        return False
    end = col + col_span
    return any(col <= target < end for target in col_set)


# --- Core redaction API --------------------------------------------------------------------------


def redact(
    page: CellPage,
    *,
    policy: RedactionPolicy,
    detector: DetectorCallback | None = None,
    image: np.ndarray | None = None,
    source_path: str | Path | None = None,
    verify_image_identity: bool = False,
) -> RedactionResult:
    """Apply `policy` to `page` (and optionally `image`), returning a page and audit report.

    Preserves geometry, identifiers, provenance and input immutability.
    """
    if not isinstance(policy, RedactionPolicy):
        raise ValueError("policy must be a RedactionPolicy instance")

    compiled = tuple((name, re.compile(pat)) for name, pat in policy.patterns)
    detection_counts: Counter[str] = Counter()
    validated_total = 0
    suspected_total = 0
    cells_redacted = 0
    unread_redacted = 0
    review_items: list[ReviewItem] = []
    redacted_positions: set[tuple[int, int, int]] = set()
    new_cells: list[ExtractedCell] = []

    for cell in page.cells:
        col_set = policy.columns_for_table(cell.table)
        review_reasons: list[str] = []

        if _intersects_columns(cell.col, cell.col_span, col_set):
            redacted_positions.add((cell.table, cell.row, cell.col))
            detection_counts["column_policy"] += 1
            validated_total += 1
            cells_redacted += 1
            if not cell.readings:
                unread_redacted += 1
                review_reasons.append("unread_redacted_column")
            if "cut_writing" in cell.flags:
                review_reasons.append("cut_writing_on_redacted_cell")
            if "outside_image" in cell.flags:
                review_reasons.append("outside_image_on_redacted_cell")
            sanitized_readings = tuple(
                _sanitize_reading(r, policy.replacement) for r in cell.readings
            )
            new_cell = dataclasses.replace(
                cell,
                flags=_with_redacted_flag(cell.flags),
                readings=sanitized_readings,
                registered=(),
            )
            new_cells.append(new_cell)
            if review_reasons:
                review_items.append(
                    ReviewItem(
                        cell_id=page.cell_id(cell),
                        table=cell.table,
                        row=cell.row,
                        col=cell.col,
                        reasons=tuple(review_reasons),
                        redacted=True,
                    )
                )
            continue

        reading_dets = [
            _detect_in_text(r.text, policy=policy, compiled_patterns=compiled, detector=detector)
            for r in cell.readings
        ]
        norm_dets: list[_Detection] = []
        for r in cell.readings:
            if r.normalized_date is not None:
                norm_dets.extend(
                    _detect_in_text(
                        r.normalized_date,
                        policy=policy,
                        compiled_patterns=compiled,
                        detector=detector,
                    )
                )
                if policy.date_of_birth:
                    norm_dets.append(_Detection(0, len(r.normalized_date), "date_of_birth"))
        reg_dets: list[_Detection] = []
        for rv in cell.registered:
            for field_text in (rv.value, rv.record):
                reg_dets.extend(
                    _detect_in_text(
                        field_text,
                        policy=policy,
                        compiled_patterns=compiled,
                        detector=detector,
                    )
                )

        all_dets = [d for sub in reading_dets for d in sub] + norm_dets + reg_dets
        if not all_dets:
            new_cells.append(cell)
            continue

        has_validated = any(not d.suspected for d in all_dets)
        has_suspected = any(d.suspected for d in all_dets)
        for d in all_dets:
            detection_counts[d.category] += 1
            if d.suspected:
                suspected_total += 1
            else:
                validated_total += 1

        if has_suspected:
            for cat in sorted({d.category for d in all_dets if d.suspected}):
                review_reasons.append(cat)

        should_redact = has_validated or (
            has_suspected and policy.action_on_suspected == "redact_and_review"
        )
        if should_redact:
            redacted_positions.add((cell.table, cell.row, cell.col))
            cells_redacted += 1
            if "cut_writing" in cell.flags:
                review_reasons.append("cut_writing_on_redacted_cell")
            if "outside_image" in cell.flags:
                review_reasons.append("outside_image_on_redacted_cell")

            # Conservative whole-cell sanitisation: only apply partial span replacement to a
            # reading when no non-reading trigger (normalised date / registered value) fired and
            # that reading matched at least as many detections per category as every sibling
            # reading. Otherwise replace the full reading so OCR-corrupted or cross-field secrets
            # cannot survive in another candidate.
            def _is_active(d: _Detection) -> bool:
                return not d.suspected or policy.action_on_suspected == "redact_and_review"

            non_reading_triggered = any(_is_active(d) for d in norm_dets) or any(
                _is_active(d) for d in reg_dets
            )
            active_per_reading = [[d for d in dets if _is_active(d)] for dets in reading_dets]
            counts_per_reading = [
                Counter(d.category for d in active) for active in active_per_reading
            ]
            max_counts: Counter[str] = Counter()
            for counts in counts_per_reading:
                for cat, n in counts.items():
                    if n > max_counts[cat]:
                        max_counts[cat] = n

            sanitized = []
            for r, active, counts in zip(
                cell.readings, active_per_reading, counts_per_reading, strict=True
            ):
                can_partial = (
                    bool(active)
                    and not non_reading_triggered
                    and all(counts[cat] >= max_n for cat, max_n in max_counts.items())
                )
                new_text = (
                    _apply_spans(r.text, [(d.start, d.end) for d in active], policy.replacement)
                    if can_partial
                    else policy.replacement
                )
                sanitized.append(_sanitize_reading(r, new_text))
            new_cells.append(
                dataclasses.replace(
                    cell,
                    flags=_with_redacted_flag(cell.flags),
                    readings=tuple(sanitized),
                    registered=(),
                )
            )
        else:
            new_cells.append(cell)

        if review_reasons:
            review_items.append(
                ReviewItem(
                    cell_id=page.cell_id(cell),
                    table=cell.table,
                    row=cell.row,
                    col=cell.col,
                    reasons=tuple(review_reasons),
                    redacted=should_redact,
                )
            )

    # Sanitise any annotated `Grid.table.cells[*].text` so JSON snapshots cannot leak.
    new_grids: list[Grid] = []
    grids_changed = False
    for table_idx, grid in enumerate(page.grids):
        if not grid.table.cells:
            new_grids.append(grid)
            continue
        col_set = policy.columns_for_table(table_idx)
        updated_annot: list[Cell] = []
        table_changed = False
        for annot in grid.table.cells:
            if annot.text is None:
                updated_annot.append(annot)
                continue
            if _intersects_columns(annot.col, annot.col_span, col_set) or (
                (table_idx, annot.row, annot.col) in redacted_positions
            ):
                updated_annot.append(dataclasses.replace(annot, text=policy.replacement))
                table_changed = True
                continue
            dets = _detect_in_text(
                annot.text, policy=policy, compiled_patterns=compiled, detector=detector
            )
            active_spans = [
                (d.start, d.end)
                for d in dets
                if not d.suspected or policy.action_on_suspected == "redact_and_review"
            ]
            if active_spans:
                updated_annot.append(
                    dataclasses.replace(
                        annot, text=_apply_spans(annot.text, active_spans, policy.replacement)
                    )
                )
                table_changed = True
            else:
                updated_annot.append(annot)
        if table_changed:
            grids_changed = True
            new_grids.append(
                dataclasses.replace(
                    grid,
                    table=dataclasses.replace(grid.table, cells=tuple(updated_annot)),
                )
            )
        else:
            new_grids.append(grid)

    redacted_page = (
        dataclasses.replace(page, grids=tuple(new_grids), cells=tuple(new_cells))
        if grids_changed
        else dataclasses.replace(page, cells=tuple(new_cells))
    )

    masked: np.ndarray | None = None
    image_verified = False
    if image is not None:
        masked, image_verified = _mask_image_checked(
            image,
            redacted_page,
            padding=policy.mask_padding,
            color=policy.mask_color,
            expand_factor=policy.mask_expand_factor,
            source_path=source_path,
            verify_identity=verify_image_identity,
        )

    report = RedactionReport(
        cells_processed=len(page.cells),
        cells_redacted=cells_redacted,
        cells_requiring_review=len(review_items),
        unread_cells_redacted=unread_redacted,
        validated_detections=validated_total,
        suspected_detections=suspected_total,
        detections=dict(sorted(detection_counts.items())),
        policy_version=policy.policy_version,
        policy_fingerprint=policy.fingerprint(),
        mode=policy.mode,
        image_masked=masked is not None,
        image_identity_verified=image_verified,
        failures=(),
    )
    return RedactionResult(
        page=redacted_page,
        report=report,
        review_items=tuple(review_items),
        masked_image=masked,
    )


def redact_cells(
    page: CellPage,
    *,
    columns: Iterable[int] | None = None,
    swedish_pnr: bool = False,
    email: bool = False,
    phone: bool = False,
    iban: bool = False,
    postal_code: bool = False,
    date_of_birth: bool = False,
    patterns: Mapping[str, str | re.Pattern[str]] | None = None,
    detector: DetectorCallback | None = None,
    mode: RedactionMode = "standard",
    replacement: str = "[MASKERAD]",
) -> CellPage:
    """Return a new `CellPage` with matching cells and personal data spans redacted.

    Convenience wrapper around `redact()` preserving backwards compatibility.
    """
    policy = RedactionPolicy(
        columns=columns,
        swedish_pnr=swedish_pnr,
        email=email,
        phone=phone,
        iban=iban,
        postal_code=postal_code,
        date_of_birth=date_of_birth,
        patterns=patterns,
        mode=mode,
        replacement=replacement,
    )
    return redact(page, policy=policy, detector=detector).page


# --- Sharing-safe metadata sanitisation ----------------------------------------------------------


def sanitize_for_sharing(
    page: CellPage,
    *,
    document_id: str | None = None,
    page_id: str | None = None,
    run_id: str | None = None,
    keep_image_sha256: bool = False,
    keep_provenance_method: bool = True,
) -> CellPage:
    """Build a sharing-oriented copy of `page` using an explicit metadata allowlist.

    Separates internal archival traceability from external sharing:
    - Replaces `document_id` and `page_id` with non-reversible random tokens unless explicit
      synthetic IDs are supplied by the caller (preserving multi-page joins when supplied).
    - Removes `image_filename`, `run_id` (unless explicitly provided), `image_sha256` (unless
      `keep_image_sha256=True`), `provenance.experiment`, `provenance.steps`,
      `provenance.references`, all linked `registered` values and annotated `Grid.table.cells`.
    - Replaces human annotator `Reading.source` values with `"annotator"` and clears
      `Reading.run_id`.
    - Preserves geometry, `geometry_id` and internally consistent `cell_id` relationships across
      JSON, JSONL, CSV, PAGE XML, Arrow and Parquet exports.
    """
    shared_doc = document_id if document_id is not None else f"shared-doc-{uuid.uuid4().hex[:12]}"
    shared_page = page_id if page_id is not None else f"shared-page-{uuid.uuid4().hex[:12]}"
    shared_provenance = Provenance(
        method=page.provenance.method if keep_provenance_method else "redacted",
        version=page.provenance.version if keep_provenance_method else "",
        experiment="",
        steps=(),
        references=(),
    )
    sanitized_cells = tuple(
        dataclasses.replace(
            cell,
            readings=tuple(
                dataclasses.replace(
                    r,
                    source="annotator" if r.kind == "annotated" else r.source,
                    run_id=None,
                )
                for r in cell.readings
            ),
            registered=(),
        )
        for cell in page.cells
    )
    sanitized_grids = tuple(
        dataclasses.replace(grid, table=dataclasses.replace(grid.table, cells=()))
        if grid.table.cells
        else grid
        for grid in page.grids
    )
    return CellPage(
        page_id=shared_page,
        document_id=shared_doc,
        width=page.width,
        height=page.height,
        origin=page.origin,
        provenance=shared_provenance,
        grids=sanitized_grids,
        cells=sanitized_cells,
        refused=page.refused,
        schema=page.schema,
        image_filename=None,
        image_sha256=page.image_sha256 if keep_image_sha256 else None,
        run_id=run_id,
    )


# --- Image redaction -----------------------------------------------------------------------------


def _expand_polygon(polygon: Sequence[tuple[float, float]], padding: float) -> np.ndarray:
    """Expand a convex polygon outward by `padding` pixels along edge normals."""
    pts = np.asarray(polygon, dtype=np.float64)
    if padding <= 0:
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


def _array_digest(image: np.ndarray) -> str:
    """Hash decoded array bytes using the same convention as `api.detect_cells`."""
    hasher = hashlib.sha256(str(image.shape).encode())
    hasher.update(np.ascontiguousarray(image))
    return hasher.hexdigest()


def _verify_image_identity(
    image: np.ndarray,
    page: CellPage,
    *,
    source_path: str | Path | None,
    verify_identity: bool,
) -> bool:
    """Verify image identity when requested or when `source_path` is provided.

    Respects the distinction between file-byte hashes (for file-backed pages) and decoded-array
    hashes (for in-memory NumPy arrays). Returns True only when a cryptographic digest matched.
    """
    if source_path is not None:
        if page.image_sha256 is None:
            if verify_identity:
                raise ValueError("page has no image_sha256 to verify against source_path")
            return False
        actual = file_hash(Path(source_path))
        if actual != page.image_sha256:
            raise ValueError("source_path SHA-256 does not match page.image_sha256")
        return True
    if not verify_identity:
        return False
    if page.image_sha256 is None:
        raise ValueError("page has no image_sha256 to verify")
    if page.image_filename is not None:
        raise ValueError(
            "page was created from an image file; pass source_path to verify file-byte SHA-256"
        )
    if _array_digest(image) != page.image_sha256:
        raise ValueError("decoded image array does not match page.image_sha256")
    return True


def _mask_image_checked(
    image: np.ndarray,
    page: CellPage,
    *,
    padding: int = 4,
    color: int | Sequence[int] = 0,
    expand_factor: float = 0.0,
    source_path: str | Path | None = None,
    verify_identity: bool = False,
) -> tuple[np.ndarray, bool]:
    if not isinstance(image, np.ndarray) or image.size == 0:
        raise ValueError("expected a non-empty image array")
    if image.ndim not in (2, 3) or (image.ndim == 3 and image.shape[2] != 3):
        raise ValueError("expected greyscale (H, W) or 3-channel (H, W, 3) image")
    if type(padding) is not int or padding < 0:
        raise ValueError("padding must be a non-negative integer")
    if (
        type(expand_factor) not in (int, float)
        or not math.isfinite(expand_factor)
        or expand_factor < 0
    ):
        raise ValueError("expand_factor must be a finite non-negative number")

    height, width = image.shape[:2]
    if (width, height) != (page.width, page.height):
        raise ValueError(
            f"image size ({width}x{height}) does not match page size ({page.width}x{page.height})"
        )

    verified = _verify_image_identity(
        image, page, source_path=source_path, verify_identity=verify_identity
    )
    fill_color = _normalize_fill_color(image, color)
    out = image.copy()
    limit = max(width, height, 1) * 4

    for cell in page.cells:
        if "redacted" not in cell.flags:
            continue
        a, b, e, d = cell.polygon
        local_height = 0.5 * (math.dist(a, d) + math.dist(b, e))
        total_pad = float(padding) + float(expand_factor) * local_height
        expanded = _expand_polygon(cell.polygon, total_pad)
        if not np.all(np.isfinite(expanded)):
            raise ValueError(f"non-finite polygon coordinates for cell {page.cell_id(cell)}")
        expanded[:, 0] = np.clip(np.rint(expanded[:, 0]), -limit, limit)
        expanded[:, 1] = np.clip(np.rint(expanded[:, 1]), -limit, limit)
        pts = expanded.astype(np.int32).reshape((-1, 1, 2))
        cv2.fillPoly(out, [pts], fill_color)

    return out, verified


def mask_image(
    image: np.ndarray,
    page: CellPage,
    *,
    padding: int = 4,
    color: int | Sequence[int] = 0,
    expand_factor: float = 0.0,
    source_path: str | Path | None = None,
    verify_identity: bool = False,
) -> np.ndarray:
    """Return a copy of `image` with every `"redacted"` cell polygon filled with opaque `color`.

    Validates image dimensions against `page.width` and `page.height`. Supply `source_path` (for
    file-backed pages) or `verify_identity=True` (for array-backed pages) to verify `image_sha256`.
    Polygons are expanded outward by `padding + expand_factor * local_cell_height` pixels.
    """
    masked, _ = _mask_image_checked(
        image,
        page,
        padding=padding,
        color=color,
        expand_factor=expand_factor,
        source_path=source_path,
        verify_identity=verify_identity,
    )
    return masked


def write_masked_image(
    image: np.ndarray,
    path: str | Path,
    *,
    mode: str = "error",
) -> None:
    """Atomically write a masked pixel array as PNG/JPEG without copying EXIF or thumbnails."""
    if not isinstance(image, np.ndarray) or image.size == 0:
        raise ValueError("expected a non-empty image array")
    target = Path(path)
    suffix = target.suffix.lower()
    if suffix not in (".png", ".jpg", ".jpeg", ".tif", ".tiff"):
        raise ValueError(f"unsupported image format: {target.suffix!r}")
    ok, encoded = cv2.imencode(suffix, image)
    if not ok:
        raise OSError(f"cannot encode masked image as {suffix}")
    with atomic(target, mode) as part:
        if part is not None:
            part.write_bytes(encoded.tobytes())
