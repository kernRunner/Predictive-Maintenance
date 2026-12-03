"""Shared functions for the PMCM01 washing-machine pipeline (used by notebooks 01 to 05).

Data flow: data/raw (JupyterHub export) -> data/processed (merged cycles, phases, features) ->
figures/ and results/.
"""
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import welch
from scipy.stats import kurtosis
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.ensemble import IsolationForest
from sklearn.metrics import confusion_matrix, roc_auc_score
from sklearn.model_selection import StratifiedKFold

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
FIGURES = ROOT / "figures"
RESULTS = ROOT / "results"

FS = 200  # vibration samples per second and sensor
SENSORS = (438, 620)
BITS = {8: "prewash inlet", 10: "main inlet", 11: "door lock", 13: "drain pump", 14: "motor ccw", 15: "motor cw"}
PHASES = ["PrewashFill", "Prewash", "PrewashDrain", "Fill", "Wash", "Drain", "Spin", "Finalisation"]
CORE_PHASES = ["Fill", "Wash", "Drain", "Spin"]  # present in both programmes
LABEL_COLORS = {"normal": "tab:blue", "abnormal": "tab:red"}


# ----------------------------------------------------------------------------- loading (phase 1)

def to_utc(values):
    """Timezone-aware UTC timestamps in nanoseconds; merge_asof needs identical key types."""
    return pd.to_datetime(values, utc=True, format="mixed").dt.as_unit("ns")


def read_table(stem):
    """Read an exported file, whichever format the export used (Parquet or gzip CSV)."""
    parquet = stem.with_name(stem.name + ".parquet")
    return pd.read_parquet(parquet) if parquet.exists() else pd.read_csv(stem.with_name(stem.name + ".csv.gz"))


def load_cycles():
    """Cycle table of the export: one row per detected cycle with label, review and notes."""
    cycles = pd.read_csv(RAW / "cycles.csv")
    for column in ("start_time", "end_time"):
        cycles[column] = to_utc(cycles[column])
    return cycles


def load_plc(cycle_id):
    """PLC rows of one cycle with the status words fixed and the relevant output bits unpacked."""
    plc = read_table(RAW / "plc" / f"cycle_{cycle_id:03d}")
    plc["time"] = to_utc(plc.pop("_time"))
    plc = plc.sort_values("time").drop_duplicates("time").reset_index(drop=True)
    # The PLC sends 16-bit words; the database stores them sign-extended, so negative values appear
    # whenever bit 15 is set (lab guide 5.2.1). Masking restores the original bits.
    for word in ("inputWord0", "outputWord0", "flagWord4"):
        plc[word] = plc[word].astype("int64") & 0xFFFF
    for bit in BITS:
        plc[f"bit{bit}"] = (plc["outputWord0"] & (1 << bit)) != 0
    return plc


def load_vibration(cycle_id):
    """Raw vibration of one cycle: one row per sample and sensor (time, sensor, x, y, z in g)."""
    vibration = read_table(RAW / "vibration" / f"cycle_{cycle_id:03d}")
    vibration["time"] = to_utc(vibration["time"])
    return vibration.sort_values(["sensor", "time"]).drop_duplicates(["sensor", "time"]).reset_index(drop=True)


def gateway_blocks(vibration, block_size=960):
    """Number of the gateway block of every sample (input sorted by sensor and time).

    The gateway sends 960 samples (4.8 s) at a time. Blocks are separated by a gap, or follow each
    other directly, in which case we cut after 960 samples.
    """
    new_run = vibration["sensor"].ne(vibration["sensor"].shift()) | (
        vibration["time"].diff() > pd.Timedelta(milliseconds=50))
    run = new_run.cumsum()
    return run * 100 + vibration.groupby(run).cumcount() // block_size


def remove_offsets(vibration):
    """Subtract every gateway block's own mean from x, y and z.

    About 5 % of the blocks arrive with their mean already removed (no gravity), the others with
    gravity and the mounting angle. Removing the mean of every block treats both kinds alike and keeps
    the vibration itself; it acts like a high-pass filter at about 0.2 Hz.
    """
    xyz = vibration[["x", "y", "z"]]
    return vibration.assign(**(xyz - xyz.groupby(gateway_blocks(vibration)).transform("mean")))


# ----------------------------------------------------------------------------- phases (phase 1)

def segment_phases(plc):
    """Phase of every PLC row of one cycle, from the output bits only (lab guide 5.4.2 and 5.5.2).

    Fill, drain and spin come straight from the bits. Prewash, Wash and Finalisation have no bit of
    their own, so they are placed by order. The anchors are the pump blocks: the last one before the
    spin is the main drain, an earlier one (long programme only) the prewash drain. Wash is the drum
    movement between the previous anchor and the main drain.

    This differs from listing 5.5.3, which anchors on the first inlet. Some cycles have no inlet
    command at all (fault 'no_water-filing', two demo runs); with inlet anchors their prewash would
    be taken for the wash.
    """
    b = {n: plc[f"bit{n}"].to_numpy() for n in BITS}
    active = b[11]
    motor = active & (b[14] | b[15]) & ~b[13]
    spin = active & b[13] & b[15]
    pump = active & b[13] & ~b[15]
    row = np.arange(len(plc))
    spin_start = row[spin][0] if spin.any() else len(plc)

    # Number the contiguous pump blocks before the spin (1, 2, ...; 0 = no pump).
    before_spin = pump & (row < spin_start)
    block = np.cumsum(before_spin & ~np.r_[False, before_spin[:-1]]) * before_spin
    main_drain = before_spin & (block == block.max())
    prewash_drain = before_spin & ~main_drain
    drain_start = row[main_drain][0] if main_drain.any() else spin_start

    def first_motor(after):
        hits = row[motor & (row > after)]
        return hits[0] if len(hits) else None

    phase = np.full(len(plc), None, dtype=object)
    wash_from = -1
    if prewash_drain.any():
        prewash_start, prewash_drain_start = first_motor(-1), row[prewash_drain][0]
        if prewash_start is not None and prewash_start < prewash_drain_start:
            phase[active & (row >= prewash_start) & (row < prewash_drain_start)] = "Prewash"
        wash_from = row[prewash_drain][-1]
    wash_start = first_motor(wash_from)
    if wash_start is not None and wash_start < drain_start:
        phase[active & (row >= wash_start) & (row < drain_start)] = "Wash"
    phase[active & (row > spin_start)] = "Finalisation"
    # Bit-defined phases last, so they win where they overlap the order-defined spans.
    phase[active & b[8]] = "PrewashFill"
    phase[active & b[10] & ~b[8]] = "Fill"
    phase[prewash_drain] = "PrewashDrain"
    phase[main_drain | (pump & (row > spin_start))] = "Drain"
    phase[spin] = "Spin"
    return pd.Series(phase, index=plc.index, name="phase")


def phase_table(plc):
    """Start, end and duration of every phase of one cycle (PLC rows with a 'phase' column)."""
    step = plc["time"].diff().median()
    table = (plc.dropna(subset=["phase"]).groupby("phase")["time"]
             .agg(start="min", end="max", rows="size").reset_index())
    table["duration_s"] = table["rows"] * step.total_seconds()  # robust if a phase is split in pieces
    return table.sort_values("start").reset_index(drop=True)


def dynamic_level(xyz):
    """Length of the vibration vector after removing each axis' mean (gravity and mounting angle)."""
    return np.linalg.norm(xyz - xyz.mean(axis=0), axis=1)


def envelope(vibration, sensor, t0, step=0.1):
    """Mean dynamic acceleration of one sensor in time bins of `step` seconds (index = bin number)."""
    part = vibration[vibration["sensor"] == sensor]
    bins = np.floor((part["time"] - t0).dt.total_seconds().to_numpy() / step).astype(int)
    return pd.Series(dynamic_level(part[["x", "y", "z"]].to_numpy())).groupby(bins).mean()


def estimate_delay(plc, vibration, sensor=438, max_lag=10.0, step=0.1):
    """How many seconds the vibration timestamps lag behind the PLC clock in one cycle.

    The drum only moves while a motor bit is on, so the drum sensor's vibration level must follow the
    motor command. We shift the vibration level against the command in 0.1 s steps (cross-correlation)
    and return the shift with the highest correlation, together with that correlation.
    """
    t0 = plc["time"].iloc[0]
    level = envelope(vibration, sensor, t0, step)
    bins = np.arange(level.index.min(), level.index.max() + 1)
    level = level.reindex(bins)
    k = np.searchsorted((plc["time"] - t0).dt.total_seconds().to_numpy(), bins * step, side="right") - 1
    command = (plc["bit14"] | plc["bit15"]).to_numpy()[np.clip(k, 0, None)] & (k >= 0)
    motor = pd.Series(command.astype(float), index=bins)
    n = int(round(max_lag / step))
    corr = pd.Series({shift * step: motor.corr(level.shift(-shift)) for shift in range(-n, n + 1)})
    return corr.idxmax(), corr.max()


def merge_plc_vibration(vibration, plc, delay_s=0.0, columns=("phase", "outputWord0", "analogIn0")):
    """Attach to every vibration sample the PLC state that was valid at that moment (lab guide 5.2.2).

    The vibration clock runs `delay_s` behind the PLC clock (see estimate_delay), so we first move the
    vibration timestamps onto the PLC clock. direction='backward' keeps causality: a sample gets the
    latest PLC row before it. Samples with no PLC row in the 2 s before them (before the cycle or in a
    PLC gap) are dropped instead of guessed.
    """
    vibration = vibration.assign(time=vibration["time"] - pd.Timedelta(seconds=delay_s))
    merged = pd.merge_asof(vibration.sort_values("time"), plc[["time", *columns]].sort_values("time"),
                           on="time", direction="backward", tolerance=pd.Timedelta(seconds=2))
    merged = merged.dropna(subset=["outputWord0"]).astype({"outputWord0": "int32", "analogIn0": "int16"})
    return merged.sort_values(["sensor", "time"]).reset_index(drop=True)


def prepare_cycle(cycle, delay_s):
    """Clean, segment and merge one cycle (a row of the cycle table).

    Returns the PLC rows with their phase, the merged vibration samples, the phase table (with the
    share of expected vibration samples per sensor) and a one-row summary for the plausibility checks.
    """
    plc = load_plc(cycle.cycle_id)
    plc["phase"] = segment_phases(plc)
    raw = load_vibration(cycle.cycle_id)
    merged = merge_plc_vibration(remove_offsets(raw), plc, delay_s)

    phases = phase_table(plc)
    counts = merged.dropna(subset=["phase"]).groupby(["phase", "sensor"]).size().unstack("sensor")
    for sensor in SENSORS:
        column = counts[sensor] if sensor in counts else pd.Series(dtype=float)
        phases[f"coverage_{sensor}"] = phases["phase"].map(column).fillna(0) / (phases["duration_s"] * FS)
    phases.insert(0, "cycle_id", cycle.cycle_id)

    # Whole-cycle coverage as in the team's first preparation notebook (raw clock, [start, end]).
    inside = raw[(raw["time"] >= cycle.start_time) & (raw["time"] < cycle.end_time)]
    motor = plc["bit14"] | plc["bit15"]
    summary = {
        "cycle_id": cycle.cycle_id,
        "programme": "long" if (phases["phase"] == "PrewashDrain").any() else "short",
        "prewash_inlet": bool(plc["bit8"].any()),
        **{f"cycle_coverage_{s}": (inside["sensor"] == s).sum() / (cycle.duration_s * FS) for s in SENSORS},
        # analogIn0 is the motor speed setpoint (lab guide table 4.1): an objective record of the settings.
        "wash_setpoint": plc.loc[(plc["phase"] == "Wash") & motor, "analogIn0"].median(),
        "spin_setpoint": plc.loc[plc["phase"] == "Spin", "analogIn0"].median(),
    }
    return plc, merged, phases, summary


def load_merged(cycle_id):
    """Merged vibration + PLC state + phase of one cycle, as written by notebook 01."""
    return pd.read_parquet(PROCESSED / "merged" / f"cycle_{cycle_id:03d}.parquet")


# ----------------------------------------------------------------------------- features (phase 3)

FEATURE_PHASES = ("Wash", "Spin")  # the phases that every programme has and that move the drum
STATISTICS = ("rms", "std", "ptp", "kurtosis", "dom_freq")
# The five statistics per phase and sensor, used as model features until phase 7. rms, std and ptp are
# absolute levels: they also change with how firmly and where a sensor is mounted.
ABSOLUTE_FEATURES = [f"{phase.lower()}_{sensor}_{stat}" for phase in FEATURE_PHASES for sensor in SENSORS
                     for stat in STATISTICS]
# The model features: shape, frequency, and ratios of two levels of the same sensor. They do not change
# when a sensor sits more firmly or at another place, which happened between recording days.
FEATURES = ([f"{phase.lower()}_{sensor}_{stat}" for phase in FEATURE_PHASES for sensor in SENSORS
             for stat in ("kurtosis", "dom_freq", "crest", "variation")]
            + [f"spin_wash_{sensor}_ratio" for sensor in SENSORS]
            + [f"wash_{sensor}_direction_asym" for sensor in SENSORS])
# Below 1 Hz there is only the slow swinging of the tub and what is left of the offset removal; the
# drum turns at 3 Hz or more in the spin even at the lowest speed setting.
MIN_FREQ = 1.0


def spectrum(part, nperseg=512):
    """Mean power spectrum of x + y + z over the gap-free stretches of `part` (Welch, 2.56 s windows).

    The gateway gaps break the signal into pieces, so we average the spectra of the pieces instead of
    taking one FFT over a signal with holes.
    """
    pieces = (part["time"].diff() > pd.Timedelta(milliseconds=50)).cumsum()
    freqs, total, n = np.array([]), 0.0, 0
    for _, piece in part.groupby(pieces):
        if len(piece) >= nperseg:
            freqs, power = welch(piece[["x", "y", "z"]].to_numpy(), fs=FS, nperseg=nperseg, axis=0)
            total, n = total + power.sum(axis=1) * len(piece), n + len(piece)
    return freqs, (total / n if n else np.array([]))


def phase_features(part):
    """Five numbers that describe the vibration of one sensor in one phase."""
    level = dynamic_level(part[["x", "y", "z"]].to_numpy())  # vibration strength, independent of mounting
    freqs, power = spectrum(part)
    keep = freqs >= MIN_FREQ
    return {
        "rms": np.sqrt(np.mean(level ** 2)),  # vibration energy
        "std": level.std(),                   # how much the strength fluctuates
        "ptp": np.ptp(level),                 # strongest single shock
        "kurtosis": kurtosis(level),          # peakiness: single impacts vs. steady vibration
        "dom_freq": freqs[keep][np.argmax(power[keep])] if keep.any() else np.nan,
    }


def direction_levels(part):
    """RMS vibration strength while the PLC commands clockwise, counter-clockwise or no rotation."""
    level = dynamic_level(part[["x", "y", "z"]].to_numpy())
    word = part["outputWord0"].to_numpy()
    cw, ccw = (word & (1 << 15)) > 0, (word & (1 << 14)) > 0
    commands = {"cw": cw & ~ccw, "ccw": ccw & ~cw, "pause": ~cw & ~ccw}
    return {name: np.sqrt(np.mean(level[chosen] ** 2)) if chosen.any() else np.nan
            for name, chosen in commands.items()}


def cycle_features(cycle_id):
    """One row per cycle: the five statistics for every feature phase and sensor, and the wash
    vibration strength per motor direction."""
    merged = load_merged(cycle_id)
    row = {"cycle_id": cycle_id}
    for phase in FEATURE_PHASES:
        for sensor in SENSORS:
            part = merged[(merged["phase"] == phase) & (merged["sensor"] == sensor)]
            row.update({f"{phase.lower()}_{sensor}_{stat}": value for stat, value in phase_features(part).items()})
            if phase == "Wash":
                levels = direction_levels(part)
                row.update({f"wash_{sensor}_rms_{d}": levels[d] for d in ("cw", "ccw")})
    return row


def model_features(stats):
    """The 20 model features (FEATURES), computed from the statistics of `cycle_features`."""
    out = pd.DataFrame(index=stats.index)
    for phase in ("wash", "spin"):
        for sensor in SENSORS:
            p = f"{phase}_{sensor}"
            out[f"{p}_kurtosis"] = stats[f"{p}_kurtosis"]
            out[f"{p}_dom_freq"] = stats[f"{p}_dom_freq"]
            out[f"{p}_crest"] = stats[f"{p}_ptp"] / stats[f"{p}_rms"]      # strongest shock vs. mean level
            out[f"{p}_variation"] = stats[f"{p}_std"] / stats[f"{p}_rms"]  # how unsteady the level is
    for sensor in SENSORS:
        # Spin energy relative to wash energy of the same sensor. Faults shift it either way: an unbalance
        # shakes the tub at spin speed, loose blocks hit the drum in the wash, a slow wash is quieter.
        out[f"spin_wash_{sensor}_ratio"] = stats[f"spin_{sensor}_rms"] / stats[f"wash_{sensor}_rms"]
        # A disconnected motor phase moves the drum in one direction only; 0 = both directions alike.
        out[f"wash_{sensor}_direction_asym"] = np.abs(np.log(stats[f"wash_{sensor}_rms_cw"]
                                                             / stats[f"wash_{sensor}_rms_ccw"]))
    return out[FEATURES]


def load_dataset(columns=FEATURES):
    """Feature matrix X, target y (1 = abnormal) and cycle table of the usable cycles, in the same order.

    X holds only vibration features (by default the 20 model features): no IDs, timestamps, labels or
    settings.
    """
    cycles = pd.read_parquet(PROCESSED / "cycles.parquet").query("usable").set_index("cycle_id")
    X = pd.read_parquet(PROCESSED / "features.parquet").loc[cycles.index, columns]
    y = (cycles["label"] == "abnormal").astype(int).rename("abnormal")
    return X, y, cycles


# ----------------------------------------------------------------------------- notes

# Fault families named in the operator notes. Checked in this order, because one note can name several
# faults: the specific actuator fault wins ("4_Blocks_Right_Rotation_off"), and a payload wins over a speed
# setting ("4_blocks_low_wash_movement_anomaly" is an unbalance at low speed).
FAULT_TYPES = {
    "actuator off": r"rotation_off|right_only|left_only|wire|spin off",
    "water inlet": r"water",
    "unbalance": r"block|weight|cube",
    "low speed": r"movement|low_wash_spin_speed",
}


def fault_type(note):
    """Fault family named in an operator note, or None if the note names no fault."""
    text = "" if pd.isna(note) else str(note).lower()
    for name, pattern in FAULT_TYPES.items():
        if re.search(pattern, text):
            return name
    return None


def task_label(cycles):
    """Label by the definition of lab task 4 (p. 14), applied to the operator notes: 1, 0 or NaN.

    Task 4: normal runs vary speed and programme on purpose; anomalies are unbalance payloads and actuator
    failures. So a payload or a removed wire makes a cycle abnormal even if its group called it normal. A
    cycle whose only named fault is a low speed, and an abnormal label without any named fault, cannot be
    judged by this definition and are left out (NaN). All other labels stay as recorded.
    """
    fault = cycles["note"].map(fault_type)
    label = (cycles["label"] == "abnormal").astype(float)
    unjudgeable = (fault == "low speed") | ((label == 1) & fault.isna())
    label[fault.isin(["unbalance", "actuator off"])] = 1.0
    label[unjudgeable] = np.nan
    return label.rename("task label")


def note_programme(note):
    """Programme written in a note ('Short-Cycle', 'Long mode', 'Programme: Short', 'Kurzprogram', ...)."""
    text = "" if pd.isna(note) else str(note).lower()
    if re.search(r"\bshort\b|kurz", text):
        return "short"
    if re.search(r"\blong\b|\bfull\b|voll|\blang", text):
        return "long"
    return None


# ----------------------------------------------------------------------------- evaluation (phase 5)

def scores(y_true, y_pred):
    """Accuracy, precision, recall (= TPR), F1 and FPR with abnormal (1) as the positive class.

    A model that never says abnormal gets precision 0 and F1 0 (no correct alarms), not an error.
    """
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "accuracy": (tp + tn) / (tp + tn + fp + fn),
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall (TPR)": tp / (tp + fn) if tp + fn else np.nan,
        "F1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else np.nan,
        "FPR": fp / (fp + tn) if fp + tn else np.nan,
    }


def cross_validate(model, X, y, splitter, groups=None, train_on=None):
    """Scores per fold, and the out-of-fold prediction and score of every cycle.

    Every cycle is predicted exactly once, by a copy of the model that was trained without it. The score
    is the predicted probability of "abnormal" (the decision value for models without probabilities).
    `train_on` (boolean Series) restricts the training cycles, e.g. to all cycles except one fault family.
    """
    predicted = pd.Series(0, index=y.index, name="predicted")
    score = pd.Series(np.nan, index=y.index, name="score")
    fold_scores = []
    for train, test in splitter.split(X, y, groups):
        if train_on is not None:
            train = train[train_on.to_numpy()[train]]
        fitted = clone(model).fit(X.iloc[train], y.iloc[train])
        predicted.iloc[test] = fitted.predict(X.iloc[test])
        score.iloc[test] = (fitted.predict_proba(X.iloc[test])[:, 1] if hasattr(fitted, "predict_proba")
                            else fitted.decision_function(X.iloc[test]))
        fold = scores(y.iloc[test], predicted.iloc[test])
        fold["AUC"] = roc_auc_score(y.iloc[test], score.iloc[test]) if y.iloc[test].nunique() == 2 else np.nan
        fold_scores.append(fold)
    return pd.DataFrame(fold_scores), predicted, score


def repeated_cv(model, X, y, repeats=10):
    """Fold scores of stratified 5-fold CV, repeated with `repeats` different shuffles (seeds 0, 1, ...).

    With 62 abnormal cycles one shuffle can be lucky or unlucky by a few cycles; the mean over 10 x 5
    folds is stable, and the std shows how much a single test fold of 39 cycles varies.
    """
    return pd.concat([cross_validate(model, X, y, StratifiedKFold(5, shuffle=True, random_state=seed))[0]
                      for seed in range(repeats)], ignore_index=True)


def mean_std(fold_scores):
    """'mean ± std' over the folds for every metric."""
    return fold_scores.agg(["mean", "std"]).T.apply(lambda r: f"{r['mean']:.2f} ± {r['std']:.2f}", axis=1)


class NoveltyDetector(ClassifierMixin, BaseEstimator):
    """Isolation Forest that learns only the normal cycles and flags what is less typical than 95 % of them.

    It never sees an abnormal cycle, so it can also flag fault types that nobody recorded. `fit` uses y
    only to pick the normal training cycles; the 95 % threshold accepts about 5 % false alarms.
    """

    def __init__(self, quantile=0.95, random_state=42):
        self.quantile = quantile
        self.random_state = random_state

    def fit(self, X, y):
        normal = X[np.asarray(y) == 0]
        self.forest_ = IsolationForest(random_state=self.random_state).fit(normal)
        self.threshold_ = np.quantile(-self.forest_.score_samples(normal), self.quantile)
        self.classes_ = np.array([0, 1])
        return self

    def decision_function(self, X):
        return -self.forest_.score_samples(X) - self.threshold_  # > 0: less typical than the threshold

    def predict(self, X):
        return (self.decision_function(X) > 0).astype(int)
