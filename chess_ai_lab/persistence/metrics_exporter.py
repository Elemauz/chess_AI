"""MetricsExporter: vuelca una serie de MetricsSnapshot (tipicamente uno por jugada
de una partida) a CSV o JSON, para analisis externo o para alimentar comparison_panel."""

import csv
import json
from dataclasses import asdict, fields
from pathlib import Path

from chess_ai_lab.instrumentation.metrics_snapshot import MetricsSnapshot

_FIELD_NAMES = [f.name for f in fields(MetricsSnapshot)]


def _snapshot_to_row(snapshot: MetricsSnapshot) -> dict:
    row = asdict(snapshot)
    row["best_move_so_far"] = row["best_move_so_far"] and str(row["best_move_so_far"])
    row["last_move_considered"] = row["last_move_considered"] and str(row["last_move_considered"])
    return row


def export_to_json(snapshots: list[MetricsSnapshot], path: Path) -> None:
    rows = [_snapshot_to_row(s) for s in snapshots]
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")


def export_to_csv(snapshots: list[MetricsSnapshot], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=_FIELD_NAMES)
        writer.writeheader()
        for snapshot in snapshots:
            writer.writerow(_snapshot_to_row(snapshot))
