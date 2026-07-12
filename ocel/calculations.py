import glob
import os, pm4py, pandas as pd
import re
import numpy as np
import ast 
from pathlib import Path
import ocel.constants as constants

def load_sorted_extended_table(path):
    ocel = pm4py.read_ocel2_json(path)
    df = ocel.get_extended_table().sort_values("ocel:timestamp")
    return df

def to_arr(v):
    if v is None:
        return None
    if isinstance(v, str):
        try:
            v = ast.literal_eval(v)
        except Exception:
            return None
    try:
        arr = np.asarray(v, dtype=float)
    except Exception:
        return None
    return arr if arr.size else None

    
def separate_robot_events(events):
    events = events.copy()
    df_events_robot1 = events[events["robot_id"] == "robot_1"].sort_values("ocel:timestamp").copy()
    df_events_robot1["time"] = pd.to_datetime(df_events_robot1["ocel:timestamp"])
    df_events_robot1["time_next"] = df_events_robot1["time"].shift(-1)
    df_events_robot1["duration"] = (df_events_robot1["time_next"] - df_events_robot1["time"]).dt.total_seconds()

    df_events_robot2 = events[events["robot_id"] == "robot_2"].sort_values("ocel:timestamp").copy()
    df_events_robot2["time"] = pd.to_datetime(df_events_robot2["ocel:timestamp"])
    df_events_robot2["time_next"] = df_events_robot2["time"].shift(-1)
    df_events_robot2["duration"] = (df_events_robot2["time_next"] - df_events_robot2["time"]).dt.total_seconds()

    df_events_robot3 = events[events["robot_id"] == "robot_3"].sort_values("ocel:timestamp").copy()
    df_events_robot3["time"] = pd.to_datetime(df_events_robot3["ocel:timestamp"])
    df_events_robot3["time_next"] = df_events_robot3["time"].shift(-1)
    df_events_robot3["duration"] = (df_events_robot3["time_next"] - df_events_robot3["time"]).dt.total_seconds()

    return df_events_robot1, df_events_robot2, df_events_robot3

def move_events(df, machines):
    df = df.copy()
    
    if "waypoint" not in df.columns:
        df["waypoint"] = None

    df_moves = df.loc[df["ocel:activity"] == "MOVE"].copy()

    if df_moves.empty:
        df_moves["distance_to_next"] = pd.Series(dtype=float)
        df_moves["velocity"] = pd.Series(dtype=float)
        df_moves["source_coordinates"] = pd.Series(dtype=object)
        df_moves["target_coordinates"] = pd.Series(dtype=object)

        df_moves["source_machine"] = pd.Series(dtype=object)
        df_moves["target_machine"] = pd.Series(dtype=object)
        return df_moves

    df_moves["target_machine"] = df_moves["waypoint"]
    df_moves["source_machine"] = df_moves["target_machine"].shift(1)

    machines_map = machines.set_index("name")["coordinates"]

    def get_coords_safe(column_series):
        names = column_series.astype(str).str.strip().str.upper()
        mapped = names.map(machines_map).fillna(names.map(zone_to_xy))
        
        return [
            val if isinstance(val, (tuple, list)) and len(val) == 2 else (np.nan, np.nan)
            for val in mapped
        ]

    src_list = get_coords_safe(df_moves["source_machine"])
    tgt_list = get_coords_safe(df_moves["target_machine"])

    coords_src = np.array(src_list)
    coords_tgt = np.array(tgt_list)

    diffs = coords_tgt - coords_src
    dists = np.linalg.norm(diffs, axis=1)

    df_moves["distance_to_next"] = dists
    
    df_moves["velocity"] = df_moves["distance_to_next"] / df_moves["duration"]
    
    df_moves["source_coordinates"] = src_list
    df_moves["target_coordinates"] = tgt_list
    
    return df_moves

def merge_moves_with_robot(df, robot):
    metrics = ["ocel:eid", "source_machine","target_machine", "source_coordinates", "target_coordinates", "distance_to_next", "velocity"]
    r1_enriched = robot.merge(df[metrics], on="ocel:eid", how="left")
    return r1_enriched

def run_pipeline(ocel_path, out_dir):
    events = load_sorted_extended_table(ocel_path)
    stem = Path(ocel_path).stem
    os.makedirs(out_dir, exist_ok=True)

    m = re.search(r"game_(.+)\.jsonocel$", ocel_path)
    gid = m.group(1) if m else None
    
    machines = load_machines(gid)

    r1, r2, r3 = separate_robot_events(events)
    
    df1 = move_events(r1.copy(), machines)
    df2 = move_events(r2.copy(), machines)
    df3 = move_events(r3.copy(), machines)

    r1_enriched = merge_moves_with_robot(df1, r1)
    r2_enriched = merge_moves_with_robot(df2, r2)
    r3_enriched = merge_moves_with_robot(df3, r3)

    robot_events_enriched = pd.concat([r1_enriched, r2_enriched, r3_enriched], ignore_index=True, sort=False).sort_values("ocel:eid", ascending=True)
    robot_events_enriched["eid_num"] = robot_events_enriched["ocel:eid"].str.extract(r"(\d+)").astype(int)
    robot_events_enriched = robot_events_enriched.sort_values("eid_num", ascending=True).drop(columns=["eid_num"])

    robot_events_enriched.to_csv(os.path.join(out_dir, f"{stem}.csv"), index=False)

def run_batch(ocel_dir, out_dir):
    ocel_dir = Path(ocel_dir)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(ocel_dir.glob("*.jsonocel"))
    if not files:
        raise FileNotFoundError(f"Keine *.jsonocel in {ocel_dir}")
    
    for f in files:
        print(f"→ verarbeite {f.name}")
        run_pipeline(str(f), str(out_dir))

def compute_mean_velocity(enriched_dir):
    files = glob.glob(os.path.join(enriched_dir, "*_events_enriched.csv"))
    if not files:
        return np.nan
    df = pd.concat((pd.read_csv(f) for f in files), ignore_index=True)
    if df.empty or "velocity" not in df.columns:
        return np.nan
    v = pd.to_numeric(df.get("velocity"), errors="coerce")
    if isinstance(v, pd.Series):
        v = v.replace([np.inf, -np.inf], np.nan)
        v = v[v > 0]
        return float(v.mean(skipna=True)) if len(v) > 0 else np.nan
    return np.nan

def compute_mean_duration_by_activity(enriched_dir, activities=("RETRIEVE","DELIVER","MOVE")):
    files = glob.glob(os.path.join(enriched_dir, "*_events_enriched.csv"))
    if not files:
        raise FileNotFoundError(f"Keine *_events_enriched.csv in {enriched_dir}")
    df = pd.concat((pd.read_csv(f) for f in files), ignore_index=True)
    
    if df.empty or "ocel:activity" not in df.columns or "duration" not in df.columns:
        return {}

    df["ocel:activity"] = df["ocel:activity"].astype(str).str.strip().str.upper()
    d = pd.to_numeric(df.get("duration"), errors="coerce")
    if isinstance(d, pd.Series):
        d = d.replace([np.inf, -np.inf], np.nan)
        d = d[d > 0]
        df = df.loc[d.index].copy()
        df["duration"] = d
    else:
        return {}

    acts = [a.upper() for a in activities]
    g = df[df["ocel:activity"].isin(acts)].groupby("ocel:activity")["duration"].mean()
    return {k.lower(): float(v) for k, v in g.to_dict().items()}

def add_duration_velocity_diffs(enriched_dir, activities=("RETRIEVE","DELIVER","MOVE")):
    files = sorted(glob.glob(os.path.join(enriched_dir, "*_events_enriched.csv")))
    if not files:
        raise FileNotFoundError(f"Keine *_events_enriched.csv in {enriched_dir}")

    df_all = pd.concat((pd.read_csv(f) for f in files), ignore_index=True)
    
    if df_all.empty or "ocel:activity" not in df_all.columns:
        return {}, {}
    
    df_all["ocel:activity"] = df_all["ocel:activity"].astype(str).str.strip().str.upper()

    dur = pd.to_numeric(df_all.get("duration"), errors="coerce")
    vel = pd.to_numeric(df_all.get("velocity"), errors="coerce")
    
    if isinstance(dur, pd.Series):
        dur = dur.replace([np.inf, -np.inf], np.nan)
    else:
        dur = pd.Series([], dtype=float)
    
    if isinstance(vel, pd.Series):
        vel = vel.replace([np.inf, -np.inf], np.nan)
    else:
        vel = pd.Series([], dtype=float)

    acts = [a.upper() for a in activities]
    mean_dur = df_all[(dur > 0) & (df_all["ocel:activity"].isin(acts))] \
        .groupby("ocel:activity")["duration"].mean().to_dict()
    mean_vel = df_all[(vel > 0) & (df_all["ocel:activity"].isin(acts))] \
        .groupby("ocel:activity")["velocity"].mean().to_dict()

    return mean_dur, mean_vel

def load_machines(game_id):
    from datetime import datetime
    
    transformed_files = os.listdir(constants.TRANSFORMED_DIRECTORY)
    
    machine_files = [f for f in transformed_files if f.startswith("machines_") and f.endswith(".csv")]
    
    if not machine_files:
        raise FileNotFoundError(f"No machines_*.csv files found in {constants.TRANSFORMED_DIRECTORY}")
    
    def extract_timestamp(filename):
        try:
            ts_str = filename.replace("machines_", "").replace(".csv", "")
            return datetime.strptime(ts_str, "%Y_%m_%d_%H_%M_%S")
        except:
            return datetime.min
    
    latest_file = max(machine_files, key=extract_timestamp)
    file_path = os.path.join(constants.TRANSFORMED_DIRECTORY, latest_file)
    
    df = pd.read_csv(file_path, sep="|", low_memory=False)
    df = df[df["game_id"] == game_id]
    df = df[["name", "rotation", "zone"]]
    s = df["zone"]
    df["coordinates"] = s.map(zone_to_xy).fillna(s)
    return df

def load_orders(game_id):
    from datetime import datetime
    
    transformed_files = os.listdir(constants.TRANSFORMED_DIRECTORY)
    
    order_files = [f for f in transformed_files if f.startswith("orders_") and f.endswith(".csv")]
    
    if not order_files:
        raise FileNotFoundError(f"No orders_*.csv files found in {constants.TRANSFORMED_DIRECTORY}")
    
    def extract_timestamp(filename):
        try:
            ts_str = filename.replace("orders_", "").replace(".csv", "")
            return datetime.strptime(ts_str, "%Y_%m_%d_%H_%M_%S")
        except:
            return datetime.min
    
    latest_file = max(order_files, key=extract_timestamp)
    file_path = os.path.join(constants.TRANSFORMED_DIRECTORY, latest_file)
    
    df = pd.read_csv(file_path, sep="|", low_memory=False)
    df = df[df["game_id"] == game_id]
    
    return df[["id", "complexity", "quantity_requested", "quantity_delivered"]]

def load_points(game_id):
    from datetime import datetime
    
    transformed_files = os.listdir(constants.TRANSFORMED_DIRECTORY)
    
    points_files = [f for f in transformed_files if f.startswith("points_") and f.endswith(".csv")]
    
    if not points_files:
        raise FileNotFoundError(f"No points_*.csv files found in {constants.TRANSFORMED_DIRECTORY}")
    
    def extract_timestamp(filename):
        try:
            ts_str = filename.replace("points_", "").replace(".csv", "")
            return datetime.strptime(ts_str, "%Y_%m_%d_%H_%M_%S")
        except:
            return datetime.min
    
    latest_file = max(points_files, key=extract_timestamp)
    file_path = os.path.join(constants.TRANSFORMED_DIRECTORY, latest_file)
    
    df = pd.read_csv(file_path, sep="|", low_memory=False)
    df = df[df["game_id"] == game_id]
    
    total_points = float(df["points"].sum()) if "points" in df.columns and len(df) > 0 else 0.0
    
    return total_points

def load_csv(path):
    df = pd.read_csv(path)
    return df

def derive_duration_time():
    out_dir = constants.KPI_CALC_OUT_DIRECTORY

    all_files = sorted(glob.glob(os.path.join(out_dir, "*.csv")))
    files = [f for f in all_files if "_with_expected" not in os.path.basename(f)]
    if not files:
        return {}
    df = pd.concat((pd.read_csv(f) for f in files), ignore_index=True)
    
    if df.empty or "ocel:activity" not in df.columns or "duration" not in df.columns:
        return {}

    df["ocel:activity"] = df["ocel:activity"].astype(str).str.strip().str.upper()
    d = pd.to_numeric(df.get("duration"), errors="coerce")
    if isinstance(d, pd.Series):
        d = d.replace([np.inf, -np.inf], np.nan)
        d = d[d > 0]
        df = df.loc[d.index].copy()
        df["duration"] = d
    else:
        return {}

    acts = [a.upper() for a in ("RETRIEVE","DELIVER","MOVE")]
    g = df[df["ocel:activity"].isin(acts)].groupby("ocel:activity")["duration"].mean()
    return {k.lower(): float(v) for k, v in g.to_dict().items()}

def derive_velocity():
    all_files = glob.glob(os.path.join(constants.KPI_CALC_OUT_DIRECTORY, "*.csv"))
    files = [f for f in all_files if "_with_expected" not in os.path.basename(f)]
    if not files:
        return np.nan
    df = pd.concat((pd.read_csv(f) for f in files), ignore_index=True)
    if df.empty:
        return np.nan
    dist = pd.to_numeric(df.get("distance_to_next"), errors="coerce")
    dur = pd.to_numeric(df.get("duration"), errors="coerce")
    if isinstance(dist, pd.Series):
        dist = dist.replace([np.inf, -np.inf], np.nan)
        dist = dist[dist > 0]
    if isinstance(dur, pd.Series):
        dur = dur.replace([np.inf, -np.inf], np.nan)
        dur = dur[dur > 0]
    total_dist = float(dist.sum()) if isinstance(dist, pd.Series) else 0.0
    total_dur = float(dur.sum()) if isinstance(dur, pd.Series) else 0.0
    if total_dist > 0 and total_dur > 0:
        return total_dist / total_dur
    return np.nan

def expected_delivery_time(velocity, duration):
    return velocity * duration

def create_expected_time(out_dir):
    all_files = sorted(glob.glob(os.path.join(out_dir, "*.csv")))
    files = [f for f in all_files if "_with_expected" not in os.path.basename(f)]
    if not files:
        raise FileNotFoundError(f"Keine *.csv (ohne _with_expected) in {out_dir}")

    output_dir = constants.KPI_CALC_OUT_WITH_EXPECTED_DIRECTORY
    os.makedirs(output_dir, exist_ok=True)

    dur_benchmarks = derive_duration_time()
    v_mean = derive_velocity()
    
    if v_mean is None or v_mean <= 0:
        v_mean = np.nan 

    for file_path in files:
        filename = os.path.basename(file_path)
        out_path = os.path.join(output_dir, filename)
        
        if os.path.exists(out_path):
            print(f"Überspringe {filename} - Ausgabedatei existiert bereits")
            continue
            
        df = pd.read_csv(file_path)
        if "ocel:activity" not in df.columns:
            continue
        
        activities = df["ocel:activity"].astype(str).str.strip().str.upper()
        
        distances = pd.to_numeric(df.get("distance_to_next"), errors="coerce").fillna(0.0)
        
        df["expected_duration"] = 0.0
                
        if pd.notna(v_mean):
            mask_move = (activities == "MOVE")
            df.loc[mask_move, "expected_duration"] = distances[mask_move] / v_mean

        mask_retrieve = (activities == "RETRIEVE")
        df.loc[mask_retrieve, "expected_duration"] = dur_benchmarks.get("retrieve", 0.0)

        mask_deliver = (activities == "DELIVER")
        df.loc[mask_deliver, "expected_duration"] = dur_benchmarks.get("deliver", 0.0)

        actual_durations = pd.to_numeric(df.get("duration"), errors="coerce").fillna(0)
        df.loc[actual_durations == 0, "expected_duration"] = 0.0
        
        df["expected_duration"] = df["expected_duration"].fillna(0.0)

        df.to_csv(out_path, index=False)
        print(f"geschrieben: {os.path.basename(out_path)}")
        
def create_expected_time_per_game(df):
    dur = derive_duration_time()
    v_mean = derive_velocity()

    def compute_expected_row(row):
        act = str(row.get("ocel:activity", "")).strip().upper()
        actual_dur = pd.to_numeric(row.get("duration"), errors="coerce")
        if pd.notna(actual_dur) and actual_dur == 0:
            return 0.0
        if act == "RETRIEVE":
            return dur.get("retrieve", np.nan)
        if act == "DELIVER":
            return dur.get("deliver", np.nan)
        if act == "MOVE":
            dist = pd.to_numeric(row.get("distance_to_next"), errors="coerce")
            if pd.notna(dist) and pd.notna(v_mean) and v_mean > 0:
                return float(dist) / float(v_mean) if dist > 0 else 0.0
            return 0.0
        return np.nan

    df["expected_duration"] = df.apply(compute_expected_row, axis=1)
    return df

zone_to_xy = {
    "C_Z71": (1, 1),
    "C_Z72": (1, 2),
    "C_Z73": (1, 3),
    "C_Z74": (1, 4),
    "C_Z75": (1, 5),
    "C_Z76": (1, 6),
    "C_Z77": (1, 7),
    "C_Z61": (2, 1),
    "C_Z62": (2, 2),
    "C_Z63": (2, 3),
    "C_Z64": (2, 4),
    "C_Z65": (2, 5),
    "C_Z66": (2, 6),
    "C_Z67": (2, 7),
    "C_Z68": (2, 8),
    "C_Z51": (3, 1),
    "C_Z52": (3, 2),
    "C_Z53": (3, 3),
    "C_Z54": (3, 4),
    "C_Z55": (3, 5),
    "C_Z56": (3, 6),
    "C_Z57": (3, 7),
    "C_Z58": (3, 8),
    "C_Z41": (4, 1),
    "C_Z42": (4, 2),
    "C_Z43": (4, 3),
    "C_Z44": (4, 4),
    "C_Z45": (4, 5),
    "C_Z46": (4, 6),
    "C_Z47": (4, 7),
    "C_Z48": (4, 8),
    "C_Z31": (5, 1),
    "C_Z32": (5, 2),
    "C_Z33": (5, 3),
    "C_Z34": (5, 4),
    "C_Z35": (5, 5),
    "C_Z36": (5, 6),
    "C_Z37": (5, 7),
    "C_Z38": (5, 8),
    "C_Z21": (6, 1),
    "C_Z22": (6, 2),
    "C_Z23": (6, 3),
    "C_Z24": (6, 4),
    "C_Z25": (6, 5),
    "C_Z26": (6, 6),
    "C_Z27": (6, 7),
    "C_Z28": (6, 8),
    "C_Z11": (7, 1),
    "C_Z12": (7, 2),
    "C_Z13": (7, 3),
    "C_Z14": (7, 4),
    "C_Z15": (7, 5),
    "C_Z16": (7, 6),
    "C_Z17": (7, 7),
    "C_Z18": (7, 8),
    "M_Z11": (8, 1),
    "M_Z12": (8, 2),
    "M_Z13": (8, 3),
    "M_Z14": (8, 4),
    "M_Z15": (8, 5),
    "M_Z16": (8, 6),
    "M_Z17": (8, 7),
    "M_Z18": (8, 8),
    "M_Z21": (9, 1),
    "M_Z22": (9, 2),
    "M_Z23": (9, 3),
    "M_Z24": (9, 4),
    "M_Z25": (9, 5),
    "M_Z26": (9, 6),
    "M_Z27": (9, 7),
    "M_Z28": (9, 8),
    "M_Z31": (10, 1),
    "M_Z32": (10, 2),
    "M_Z33": (10, 3),
    "M_Z34": (10, 4),
    "M_Z35": (10, 5),
    "M_Z36": (10, 6),
    "M_Z37": (10, 7),
    "M_Z38": (10, 8),
    "M_Z41": (11, 1),
    "M_Z42": (11, 2),
    "M_Z43": (11, 3),
    "M_Z44": (11, 4),
    "M_Z45": (11, 5),
    "M_Z46": (11, 6),
    "M_Z47": (11, 7),
    "M_Z48": (11, 8),
    "M_Z51": (12, 1),
    "M_Z52": (12, 2),
    "M_Z53": (12, 3),
    "M_Z54": (12, 4),
    "M_Z55": (12, 5),
    "M_Z56": (12, 6),
    "M_Z57": (12, 7),
    "M_Z58": (12, 8),
    "M_Z61": (13, 1),
    "M_Z62": (13, 2),
    "M_Z63": (13, 3),
    "M_Z64": (13, 4),
    "M_Z65": (13, 5),
    "M_Z66": (13, 6),
    "M_Z67": (13, 7),
    "M_Z68": (13, 8),
    "M_Z71": (14, 1),
    "M_Z72": (14, 2),
    "M_Z73": (14, 3),
    "M_Z74": (14, 4),
    "M_Z75": (14, 5),
    "M_Z76": (14, 6),
    "M_Z77": (14, 7),
    "M_Z78": (14, 8),
}

if __name__ == "__main__":
    ocel_dir = constants.OBJECT_CENTRIC_EVENT_LOG_DIRECTORY
    out_dir = constants.KPI_CALC_OUT_DIRECTORY
    
    run_batch(ocel_dir=ocel_dir, out_dir=out_dir)
    create_expected_time(out_dir=out_dir)
