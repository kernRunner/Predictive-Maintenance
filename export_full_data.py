"""Freeze the PLC, annotations, and both vibration sensors for all complete cycles."""

import json
from getpass import getpass
from pathlib import Path

import numpy as np
import pandas as pd
from influxdb_client import InfluxDBClient

INFLUX_URL = "http://labplenk.hof-university.de:8086"
INFLUX_ORG = "mein-zuhause"
INFLUX_BUCKET = "wama-daten"
DATA_DIR = Path(__file__).resolve().parent / ".pmcm-full-data"
DOOR_LOCK_BIT = 11
PLC_GAP_LIMIT = pd.Timedelta(seconds=5)
SENSORS = (438, 620)
PLC_FIELDS = ("outputWord0", "inputWord0", "flagWord4", "analogIn0", "stepNr")
VIBRATION_FIELDS = [f"{axis}Axis_{sensor}" for sensor in SENSORS for axis in "xyz"]

def to_utc(values):
    """Timezone-aware UTC timestamps in nanoseconds (merge_asof needs identical key types)."""
    return pd.to_datetime(values, utc=True, format="mixed").dt.as_unit("ns")


def detect_cycles(plc):
    """Complete cycles from door-lock bit 11: rising edge = start, falling edge = end.

    Same logic as PMCM01_Data_Preparation.ipynb, so cycle 1 is still the oldest cycle and the IDs match.
    """
    plc = plc.sort_values("_time").drop_duplicates("_time").reset_index(drop=True)
    word = plc["outputWord0"].astype("int64") & 0xFFFF  # the 16-bit word arrives sign-extended (lab guide 5.2.1)
    active = (word & (1 << DOOR_LOCK_BIT)) != 0
    gap = plc["_time"].diff() > PLC_GAP_LIMIT
    previous = active.shift(fill_value=False)
    # The first sample after a recording gap cannot prove an edge, so it neither starts nor ends a cycle.
    is_start = active & ~previous & ~gap
    is_end = ~active & previous & ~gap

    intervals, current_start = [], None
    for time, has_gap, starts, ends in zip(plc["_time"], gap, is_start, is_end):
        if has_gap:
            current_start = None  # never join activity across missing PLC data
        if starts:
            current_start = time
        if ends and current_start is not None:
            intervals.append((current_start, time))
            current_start = None
    cycles = pd.DataFrame(intervals, columns=["start_time", "end_time"])
    cycles.insert(0, "cycle_id", np.arange(1, len(cycles) + 1))
    cycles["duration_s"] = (cycles["end_time"] - cycles["start_time"]).dt.total_seconds()
    return cycles


def to_long_vibration(vibration):
    """Pivoted `tail` rows -> one row per sample and sensor: time, sensor, x, y, z.

    The two sensors sample independently, so a pivoted row holds the three axes of one sensor and
    NaN for the other one.
    """
    parts = []
    for sensor in SENSORS:
        axes = [f"{axis}Axis_{sensor}" for axis in "xyz"]
        part = vibration.reindex(columns=["_time", *axes])
        part = part[part[axes].notna().any(axis=1)]
        part.columns = ["time", "x", "y", "z"]
        part.insert(1, "sensor", sensor)
        if len(part):
            parts.append(part)
    if not parts:
        return pd.DataFrame(columns=["time", "sensor", "x", "y", "z"])
    long = pd.concat(parts, ignore_index=True)
    long["sensor"] = long["sensor"].astype("int16")
    for axis in "xyz":  # the sensors deliver 4-byte floats, so float32 loses nothing and halves the size
        long[axis] = pd.to_numeric(long[axis], errors="coerce").astype("float32")
    return long.sort_values(["sensor", "time"]).reset_index(drop=True)


def window_query(measurement, start, stop, fields=None):
    """Flux query for one measurement between two timestamps, one column per field."""
    field_filter = ""
    if fields:
        field_filter = "\n  |> filter(fn: (r) => " + " or ".join(f'r._field == "{f}"' for f in fields) + ")"
    return f'''
from(bucket: "{INFLUX_BUCKET}")
  |> range(start: time(v: "{start.isoformat()}"), stop: time(v: "{stop.isoformat()}"))
  |> filter(fn: (r) => r._measurement == "{measurement}"){field_filter}
  |> pivot(rowKey: ["_time"], columnKey: ["_field"], valueColumn: "_value")
'''


def query_frame(api, flux):
    """Return one table, dropping Flux transport fields."""
    result = api.query_data_frame(flux)
    if isinstance(result, list):
        result = pd.concat(result, ignore_index=True) if result else pd.DataFrame()
    result = result.drop(columns=["result", "table", "_start", "_stop", "_measurement"], errors="ignore")
    if "_time" in result:
        result["_time"] = to_utc(result["_time"])
    return result


def save_parquet(frame, path):
    temporary = path.with_suffix(".tmp")
    try:
        frame.to_parquet(temporary, index=False)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def export_data(api, destination):
    destination.mkdir(parents=True, exist_ok=True)
    manifest_path = destination / "snapshot.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest["complete"]:
            print(f"Snapshot already complete: {destination}")
            return
    else:
        manifest = {"cutoff_utc": pd.Timestamp.now(tz="UTC").isoformat(), "complete": False}
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    cutoff = pd.Timestamp(manifest["cutoff_utc"])
    beginning = pd.Timestamp(0, tz="UTC")
    annotations_path = destination / "annotations.parquet"
    plc_path = destination / "plc.parquet"
    if not annotations_path.exists():
        observations = query_frame(api, window_query("cycle_description", beginning, cutoff))
        if "_time" not in observations or "machine_cycle" not in observations:
            raise ValueError("No operator annotations with labels were returned.")
        save_parquet(observations, annotations_path)
    if not plc_path.exists():
        plc = query_frame(api, window_query("WaMa", beginning, cutoff, ["outputWord0"]))
        if "_time" not in plc or "outputWord0" not in plc:
            raise ValueError("No PLC status history was returned.")
        save_parquet(plc[["_time", "outputWord0"]].rename(columns={"outputWord0": "_value"}), plc_path)

    cycles = detect_cycles(pd.read_parquet(plc_path).rename(columns={"_value": "outputWord0"}))
    if cycles.empty:
        raise ValueError("No complete cycles found within the snapshot.")
    for folder in ("plc", "vibration"):
        (destination / folder).mkdir(exist_ok=True)
    for position, cycle in enumerate(cycles.itertuples(index=False), start=1):
        filename = f"cycle_{cycle.cycle_id:03d}.parquet"
        plc_file = destination / "plc" / filename
        if not plc_file.exists():
            margin = pd.Timedelta(seconds=1)
            plc = query_frame(api, window_query(
                "WaMa", cycle.start_time - margin, min(cycle.end_time + margin, cutoff), PLC_FIELDS,
            ))
            missing = set(("_time", *PLC_FIELDS)) - set(plc)
            if missing:
                raise ValueError(f"Cycle {cycle.cycle_id} is missing PLC fields: {sorted(missing)}")
            save_parquet(plc, plc_file)

        vibration_file = destination / "vibration" / filename
        if not vibration_file.exists():
            margin = pd.Timedelta(seconds=12)
            waveform = query_frame(api, window_query(
                "tail", cycle.start_time - margin, min(cycle.end_time + margin, cutoff), VIBRATION_FIELDS,
            ))
            if "_time" not in waveform:
                waveform = pd.DataFrame(columns=["_time", *VIBRATION_FIELDS])
            save_parquet(to_long_vibration(waveform), vibration_file)
        if position % 10 == 0 or position == len(cycles):
            print(f"{position}/{len(cycles)} cycles exported", flush=True)

    temporary = manifest_path.with_suffix(".tmp")
    manifest.update(complete=True, cycles=len(cycles))
    temporary.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    temporary.replace(manifest_path)


if __name__ == "__main__":
    with InfluxDBClient(url=INFLUX_URL, token=getpass("InfluxDB token: "),
                        org=INFLUX_ORG, timeout=300_000) as client:
        export_data(client.query_api(), DATA_DIR)
