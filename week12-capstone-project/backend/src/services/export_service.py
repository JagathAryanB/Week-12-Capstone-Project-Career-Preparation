"""CSV and PDF report export service for project tasks and status summaries."""

import csv
import io
from typing import Iterable, List

from models.project import Project
from models.task import Task


def export_tasks_csv(project: Project, tasks: Iterable[Task]) -> bytes:
    """Generate a UTF-8 CSV report for all tasks in a project."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "Project Key",
            "Task ID",
            "Title",
            "Status",
            "Priority",
            "Story Points",
            "Start Date",
            "Due Date",
            "Tags",
        ]
    )
    for task in tasks:
        writer.writerow(
            [
                project.key,
                task.id,
                task.title,
                task.status,
                task.priority,
                task.story_points,
                task.start_date.isoformat() if task.start_date else "",
                task.due_date.isoformat() if task.due_date else "",
                ",".join(task.tags or []),
            ]
        )
    return buffer.getvalue().encode("utf-8")


def _escape_pdf_text(text: str) -> str:
    """Escape special PDF literal string characters and restrict to ASCII-safe glyphs."""
    ascii_safe = text.encode("latin-1", "replace").decode("latin-1")
    return ascii_safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def export_tasks_pdf(project: Project, tasks: List[Task]) -> bytes:
    """Build a valid single/multi-page PDF 1.4 summary report using pure Python."""
    lines: List[str] = [
        f"TaskFlow Pro - Project Report: {project.name} ({project.key})",
        f"Status: {project.status.upper()} | Total Tasks: {len(tasks)}",
        "-" * 72,
    ]
    for task in tasks[:40]:
        due = task.due_date.isoformat() if task.due_date else "No due date"
        lines.append(
            f"[{task.status.upper():11}] ({task.priority:6}) #{task.id} {task.title[:42]} | {task.story_points}pt | {due}"
        )
    if len(tasks) > 40:
        lines.append(f"... and {len(tasks) - 40} more tasks.")

    # Build content stream with Helvetica font
    stream_ops = ["BT", "/F1 10 Tf", "40 760 Td", "14 TL"]
    for idx, line in enumerate(lines):
        escaped = _escape_pdf_text(line)
        if idx == 0:
            stream_ops.append(f"({escaped}) Tj")
        else:
            stream_ops.append(f"T* ({escaped}) Tj")
    stream_ops.append("ET")
    stream_bytes = "\n".join(stream_ops).encode("latin-1")

    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        ),
    ]

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(pdf))
        pdf.extend(obj)

    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    pdf.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        pdf.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

    pdf.extend(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF\n"
        ).encode("latin-1")
    )
    return bytes(pdf)

