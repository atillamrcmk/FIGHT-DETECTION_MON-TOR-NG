from __future__ import annotations

import json
from statistics import median


def video_decision(frames: list[dict], status: str) -> dict:
    valid = [row for row in frames if row.get("error_status") is None and row.get("risk_score") is not None]
    if status != "COMPLETED" or not valid:
        return {
            "prediction": None,
            "status": "FAILED",
            "observation_status": "FAILED",
            "max_risk_score": None,
            "mean_risk_score": None,
            "median_risk_score": None,
            "p95_risk_score": None,
            "normal_ms": None,
            "warning_ms": None,
            "alarm_ms": None,
            "alarm_count": 0,
            "alarm_level_frames": 0,
            "first_alarm_time_ms": None,
            "processed_frames": len(frames),
            "valid_observation_ratio": None,
            "processing_time_ms": sum(float(row.get("processing_time_ms") or 0.0) for row in frames),
            "mean_fps": None,
            "secondary_warning": None,
            "components_at_max": {},
            "intervals": [],
        }
    scores = [float(row["risk_score"]) for row in valid]
    durations = {"NORMAL": 0.0, "UYARI": 0.0, "ALARM": 0.0}
    alarm_count = 0
    alarm_frames = 0
    first_alarm = None
    detected = 0
    peak = max(valid, key=lambda row: float(row["risk_score"]))
    for row in valid:
        duration = float(row.get("frame_duration_ms") or 0.0)
        level = str(row["risk_level"])
        if level in durations:
            durations[level] += duration
        if level == "ALARM":
            alarm_frames += 1
        if row.get("alarm_state") == "TRIGGERED":
            alarm_count += 1
            if first_alarm is None:
                first_alarm = row.get("timestamp_ms")
        if int(row.get("detected_person_count") or 0) > 0:
            detected += 1
    total_ms = sum(float(row["processing_time_ms"]) for row in valid)
    return {
        "prediction": "VIOLENT" if alarm_count else "NON_VIOLENT",
        "status": "COMPLETED",
        "observation_status": "INSUFFICIENT" if detected == 0 else "OBSERVED",
        "max_risk_score": scores and max(scores),
        "mean_risk_score": sum(scores) / len(scores),
        "median_risk_score": float(median(scores)),
        "p95_risk_score": _percentile(scores, 0.95),
        "normal_ms": durations["NORMAL"],
        "warning_ms": durations["UYARI"],
        "alarm_ms": durations["ALARM"],
        "alarm_count": alarm_count,
        "alarm_level_frames": alarm_frames,
        "first_alarm_time_ms": first_alarm,
        "processed_frames": len(valid),
        "valid_observation_ratio": detected / len(valid),
        "processing_time_ms": total_ms,
        "mean_fps": (1000.0 * len(valid) / total_ms) if total_ms else None,
        "secondary_warning": any(row["risk_level"] in {"UYARI", "ALARM"} for row in valid),
        "components_at_max": peak.get("components") or {},
        "intervals": _intervals(valid),
    }


def _intervals(frames: list[dict]) -> list[dict]:
    intervals = []
    current = None
    for row in frames:
        level = row.get("risk_level")
        if level not in {"UYARI", "ALARM"}:
            if current:
                intervals.append(current)
                current = None
            continue
        if current and current["level"] == level:
            current["end_ms"] = row.get("timestamp_ms")
            continue
        if current:
            intervals.append(current)
        current = {"level": level, "start_ms": row.get("timestamp_ms"), "end_ms": row.get("timestamp_ms")}
    if current:
        intervals.append(current)
    return intervals


def _percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * p
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (position - low)


def camera_table(rows: list[dict]) -> list[dict]:
    grouped: dict[str, list[dict]] = {}
    for row in rows:
        if row.get("status") != "COMPLETED":
            continue
        grouped.setdefault(row["incident_group_id"], []).append(row)
    table = []
    for group, members in sorted(grouped.items()):
        if len(members) != 2:
            continue
        left, right = sorted(members, key=lambda item: str(item.get("camera_id")))
        left_ok = left["prediction"] == left["label"]
        right_ok = right["prediction"] == right["label"]
        if left_ok and right_ok:
            outcome = "both_correct"
        elif left_ok or right_ok:
            outcome = "one_correct"
        else:
            outcome = "both_wrong"
        table.append(
            {
                "incident_group_id": group,
                "label": left["label"],
                "prediction_cam_a": left["prediction"],
                "prediction_cam_b": right["prediction"],
                "camera_a": left.get("camera_id"),
                "camera_b": right.get("camera_id"),
                "agreement": left["prediction"] == right["prediction"],
                "outcome": outcome,
                "max_risk_abs_diff": abs(float(left["max_risk_score"]) - float(right["max_risk_score"])),
            }
        )
    return table


def dump_json(path, payload) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
