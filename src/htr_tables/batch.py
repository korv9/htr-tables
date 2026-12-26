"""Sequential, restartable extraction. One writer owns a volume directory."""

import hashlib
import json
from collections import Counter
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

import cv2
import numpy as np

from htr_tables.api import _COLUMNS, _ROWS, _path_key, detect_cells
from htr_tables.cells import SCHEMA
from htr_tables.files import atomic, file_hash, write_whole
from htr_tables.redact import DetectorCallback, RedactionPolicy, RedactionReport, redact


@dataclass(frozen=True)
class PageResult:
    source: str
    page_id: str
    output: str
    status: Literal["successful", "failed", "skipped"]
    image_sha256: str | None = None
    output_sha256: str | None = None
    error: str | None = None


@dataclass(frozen=True)
class BatchReport:
    document_id: str
    run_id: str
    config_id: str
    pages: tuple[PageResult, ...]
    redaction_report: RedactionReport | None = None

    @property
    def successful(self) -> int:
        return sum(p.status == "successful" for p in self.pages)

    @property
    def failed(self) -> int:
        return sum(p.status == "failed" for p in self.pages)

    @property
    def skipped(self) -> int:
        return sum(p.status == "skipped" for p in self.pages)


def _complete(
    receipt: Path, output: Path, expected: dict[str, str]
) -> tuple[str, dict[str, Any] | None] | None:
    if not receipt.is_file() or not output.is_file():
        return None
    try:
        stored = json.loads(receipt.read_text("utf-8"))
    except ValueError:
        return None
    if isinstance(stored, dict) and stored.get("inputs") == expected:
        digest = file_hash(output)
        if stored.get("output_sha256") == digest:
            report_data = stored.get("redaction_report")
            return digest, report_data if isinstance(report_data, dict) else None
    return None


def _aggregate_reports(
    reports: list[dict[str, Any]],
    policy: RedactionPolicy,
    failures: list[str],
) -> RedactionReport:
    detections: Counter[str] = Counter()
    cells_processed = 0
    cells_redacted = 0
    cells_review = 0
    unread_redacted = 0
    validated = 0
    suspected = 0
    for item in reports:
        cells_processed += int(item.get("cells_processed", 0))
        cells_redacted += int(item.get("cells_redacted", 0))
        cells_review += int(item.get("cells_requiring_review", 0))
        unread_redacted += int(item.get("unread_cells_redacted", 0))
        validated += int(item.get("validated_detections", 0))
        suspected += int(item.get("suspected_detections", 0))
        for key, count in item.get("detections", {}).items():
            detections[str(key)] += int(count)
    return RedactionReport(
        cells_processed=cells_processed,
        cells_redacted=cells_redacted,
        cells_requiring_review=cells_review,
        unread_cells_redacted=unread_redacted,
        validated_detections=validated,
        suspected_detections=suspected,
        detections=dict(sorted(detections.items())),
        policy_version=policy.policy_version,
        policy_fingerprint=policy.fingerprint(),
        mode=policy.mode,
        image_masked=False,
        image_identity_verified=False,
        failures=tuple(failures),
    )


def process_batch(
    sources: Iterable[str | Path],
    path: str | Path,
    *,
    document_id: str,
    run_id: str,
    resume: bool = True,
    redaction: RedactionPolicy | None = None,
    detector: DetectorCallback | None = None,
) -> BatchReport:
    """Detect cells for a volume, optionally applying a `RedactionPolicy` before writing.

    A new run, detector revision or redaction policy invalidates checkpoints so unredacted
    outputs are never reused as redacted outputs. If redaction fails on a page, no unredacted
    output is written and any stale output for that page is removed.
    """
    if any(not isinstance(s, str) or not s.strip() for s in (document_id, run_id)):
        raise ValueError("document_id and run_id must be non-empty strings")
    if redaction is not None and not isinstance(redaction, RedactionPolicy):
        raise ValueError("redaction must be a RedactionPolicy instance or None")
    if detector is not None and redaction is None:
        raise ValueError("detector requires a RedactionPolicy")

    root = Path(path)
    marker = root / ".htr-tables-volume"
    redaction_marker = root / ".htr-tables-redaction"
    if marker.is_file():
        if marker.read_text("utf-8") != document_id:
            raise ValueError("output belongs to another document")
        if redaction is None and redaction_marker.is_file():
            raise ValueError("cannot run unredacted batch into a redacted volume directory")
    else:
        if root.exists() and any(root.iterdir()):
            raise ValueError("choose a new or empty volume output directory")
        with atomic(marker, "error") as part:
            assert part
            part.write_text(document_id, encoding="utf-8", newline="\n")

    if redaction is not None:
        policy_fp = redaction.fingerprint()
        with atomic(redaction_marker, "overwrite") as part:
            assert part
            part.write_text(policy_fp, encoding="utf-8", newline="\n")

    files = sorted({Path(p).resolve() for p in sources}, key=lambda p: p.as_posix())
    settings = json.dumps([asdict(_COLUMNS), asdict(_ROWS)], sort_keys=True, allow_nan=False)
    params = hashlib.sha256(settings.encode()).hexdigest()
    config = f"M0+R1/v1/{SCHEMA}/opencv-{cv2.__version__}/numpy-{np.__version__}/{params}"
    if redaction is not None:
        ext_tag = "-ext" if detector is not None else ""
        config += f"/redaction-{redaction.policy_version}-{redaction.fingerprint()}{ext_tag}"

    results: list[PageResult] = []
    page_redaction_reports: list[dict[str, Any]] = []
    redaction_failures: list[str] = []

    for source in files:
        key = _path_key(source)
        page_id = f"page-{key}"
        output = root / "pages" / f"{page_id}.json"
        receipt = root / "checkpoints" / f"{page_id}.json"
        info = (str(source), page_id, output.relative_to(root).as_posix())
        digest = None
        try:
            digest = file_hash(source)
            inputs = dict(
                document_id=document_id,
                page_id=page_id,
                run_id=run_id,
                config_id=config,
                image_sha256=digest,
            )
            done = _complete(receipt, output, inputs) if resume else None
            if done is not None:
                done_digest, saved_report = done
                if redaction is None or saved_report is not None:
                    if saved_report is not None:
                        page_redaction_reports.append(saved_report)
                    results.append(PageResult(*info, "skipped", digest, done_digest))
                    continue
            page = detect_cells(source, document_id=document_id, page_id=page_id, run_id=run_id)
            if page.image_sha256 != digest:
                raise ValueError("source changed during detection")
            page_report_dict: dict[str, Any] | None = None
            if redaction is not None:
                redacted = redact(page, policy=redaction, detector=detector)
                page = redacted.page
                page_report_dict = redacted.report.to_dict()
                page_redaction_reports.append(page_report_dict)
            page.write.json(output, mode="overwrite")
            checksum = file_hash(output)
            receipt_data: dict[str, Any] = dict(inputs=inputs, output_sha256=checksum)
            if page_report_dict is not None:
                receipt_data["redaction_report"] = page_report_dict
            write_whole(receipt, receipt_data)
            results.append(PageResult(*info, "successful", digest, checksum))
        except (OSError, ValueError, RuntimeError, ArithmeticError, cv2.error) as error:
            if redaction is not None:
                # Fail closed: never leave a stale unredacted output behind if redaction fails.
                output.unlink(missing_ok=True)
                receipt.unlink(missing_ok=True)
                redaction_failures.append(f"{page_id}: {type(error).__name__}")
            results.append(
                PageResult(*info, "failed", digest, error=f"{type(error).__name__}: {error}")
            )

    aggregate_report = (
        _aggregate_reports(page_redaction_reports, redaction, redaction_failures)
        if redaction is not None
        else None
    )
    report = BatchReport(document_id, run_id, config, tuple(results), aggregate_report)
    # Private processing manifest (contains local source paths).
    write_whole(root / "manifest.json", asdict(report))
    if aggregate_report is not None:
        # Aggregate redaction report without source paths, filenames or PII.
        write_whole(root / "redaction_report.json", aggregate_report.to_dict())
    return report
