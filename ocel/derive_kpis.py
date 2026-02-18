import glob
import os
import re
import sys
from typing import Any
import pandas as pd
import numpy as np
from pathlib import Path
import ocel.constants as constants
import ocel.calculations as calculations
import itertools
import math

def calculate_cv(data_list):
    if not data_list:
        return 0.0
    array = np.array(data_list)
    mean = np.mean(array)
    if mean == 0:
        return 0.0
    return round(np.std(array) / mean, 4)

def sum_expected_time_per_game(out_dir=constants.KPI_CALC_OUT_WITH_EXPECTED_DIRECTORY):
    files = sorted(glob.glob(os.path.join(out_dir, "*.csv")))
    if not files:
        raise FileNotFoundError(f"Keine *.csv in {out_dir}. Bitte zuerst create_expected_time() ausführen.")

    totals = []
    for file_path in files:
        df = pd.read_csv(file_path)
        exp = pd.to_numeric(df.get("expected_duration"), errors="coerce")
        if isinstance(exp, pd.Series):
            exp = exp.replace([np.inf, -np.inf], np.nan)
            total = float(exp.fillna(0).sum())
        else:
            total = 0.0
        totals.append((os.path.basename(file_path), total))
    for name, total in totals:
        print(f"{name}: expected_total_seconds={total:.3f}")
    return totals

def sum_duration_per_game(out_dir=constants.KPI_CALC_OUT_DIRECTORY):
    files = sorted(glob.glob(os.path.join(out_dir, "*_with_expected.csv")))
    if not files:
        raise FileNotFoundError(f"Keine *_with_expected.csv in {out_dir}. Bitte zuerst create_expected_time() ausführen.")

    totals = []
    for file_path in files:
        df = pd.read_csv(file_path)
        dur = pd.to_numeric(df.get("duration"), errors="coerce")
        if isinstance(dur, pd.Series):
            dur = dur.replace([np.inf, -np.inf], np.nan)
            total = float(dur[dur > 0].sum())
        else:
            total = 0.0
        totals.append((os.path.basename(file_path), total))
    for name, total in totals:
        print(f"{name}: duration_total_seconds={total:.3f}")
    return totals

def sum_duration_and_expected_time_per_game(out_dir=constants.KPI_CALC_OUT_DIRECTORY):
    files = sorted(glob.glob(os.path.join(out_dir, "*_with_expected.csv")))
    if not files:
        raise FileNotFoundError(f"Keine *_with_expected.csv in {out_dir}. Bitte zuerst create_expected_time() ausführen.")

    results = []
    for file_path in files:
        df = pd.read_csv(file_path)
        dur = pd.to_numeric(df.get("duration"), errors="coerce")
        exp = pd.to_numeric(df.get("expected_duration"), errors="coerce")
        if isinstance(dur, pd.Series):
            dur = dur.replace([np.inf, -np.inf], np.nan)
            total_dur = float(dur[dur > 0].sum())
        else:
            total_dur = 0.0
        if isinstance(exp, pd.Series):
            exp = exp.replace([np.inf, -np.inf], np.nan)
            total_exp = float(exp.fillna(0).sum())
        else:
            total_exp = 0.0
        results.append((os.path.basename(file_path), total_dur, total_exp))
    for name, t_dur, t_exp in results:
        print(f"{name}: duration_total_seconds={t_dur:.3f}, expected_total_seconds={t_exp:.3f}")
    return results

def order_duration_all_games_mean(out_dir=constants.KPI_CALC_OUT_DIRECTORY):
    files = sorted(glob.glob(os.path.join(out_dir, "*_with_expected.csv")))
    if not files:
        raise FileNotFoundError(f"Keine *_with_expected.csv in {out_dir}. Bitte zuerst create_expected_time() ausführen.")

    all_durations = []
    per_game_stats = []

    for file_path in files:
        filename = os.path.basename(file_path)
        if filename.startswith("config_6_event_log_game_"):
            game_id = filename.replace("config_6_event_log_game_", "").replace("_with_expected.csv", "")
        else:
            match = re.search(r"game_([a-f0-9]+)", filename)
            game_id = match.group(1) if match else None
        
        if game_id:
            df_temp = pd.read_csv(file_path)
            _, durations_by_order, orders_completed, _ = order_duration_per_game(df_temp, game_id)
        else:
            continue
        
        durations = []
        for v in durations_by_order.values():
            if isinstance(v, dict):
                durations.append(v['duration'])
            else:
                durations.append(v)

        per_game_stats.append((
            os.path.basename(file_path),
            orders_completed,
            float(np.mean(durations)) if durations else np.nan
        ))
        all_durations.extend(durations)

    global_mean = float(np.mean(all_durations)) if all_durations else float("nan")
    print(f"Mean Cycle Time: {global_mean:.3f}" if all_durations else "Global mean order duration (s): nan")
    return per_game_stats, global_mean

def mean_duration_by_complexity_all_games(out_dir=constants.KPI_CALC_OUT_WITH_EXPECTED_DIRECTORY):
    files = sorted(glob.glob(os.path.join(out_dir, "*.csv")))
    if not files:
        raise FileNotFoundError(f"Keine *.csv in {out_dir}. Bitte zuerst create_expected_time() ausführen.")
    
    all_durations_by_complexity = {}
    
    for file_path in files:
        filename = os.path.basename(file_path)
        if filename.startswith("config_6_event_log_game_"):
            game_id = filename.replace("config_6_event_log_game_", "").replace(".csv", "")
        else:
            match = re.search(r"game_([a-f0-9]+)", filename)
            game_id = match.group(1) if match else None
        
        if not game_id:
            continue
        
        try:
            df_temp = pd.read_csv(file_path)
            mean_duration_by_complexity, _, _, _ = order_duration_per_game(df_temp, game_id)
            
            for complexity, mean_duration in mean_duration_by_complexity.items():
                if complexity not in all_durations_by_complexity:
                    all_durations_by_complexity[complexity] = []
                all_durations_by_complexity[complexity].append(mean_duration)
            
        except Exception as e:
            print(f"Warnung: Fehler bei {filename}: {e}", file=sys.stderr)
            continue
    
    global_mean_by_complexity = {}
    for complexity, mean_durations in all_durations_by_complexity.items():
        if mean_durations:
            global_mean_by_complexity[complexity] = float(np.mean(mean_durations))
        else:
            global_mean_by_complexity[complexity] = 0.0
            
    return global_mean_by_complexity

def mean_duration_order_all_games(out_dir=constants.KPI_CALC_OUT_WITH_EXPECTED_DIRECTORY):
    files = sorted(glob.glob(os.path.join(out_dir, "*.csv")))
    if not files:
        raise FileNotFoundError(f"Keine *.csv in {out_dir}. Bitte zuerst create_expected_time() ausführen.")
    
    all_durations = []
    
    for file_path in files:
        filename = os.path.basename(file_path)
        if filename.startswith("config_6_event_log_game_"):
            game_id = filename.replace("config_6_event_log_game_", "").replace(".csv", "")
        else:
            match = re.search(r"game_([a-f0-9]+)", filename)
            game_id = match.group(1) if match else None
        
        if not game_id:
            continue
        
        try:
            df_temp = pd.read_csv(file_path)
            _, durations_by_order, _, _ = order_duration_per_game(df_temp, game_id)
            
            for order_data in durations_by_order.values():
                if isinstance(order_data, dict):
                    all_durations.append(order_data['duration'])
                else:
                    all_durations.append(order_data)
        except Exception as e:
            print(f"Warnung: Fehler bei {filename}: {e}", file=sys.stderr)
            continue
    
    global_mean_duration = float(np.mean(all_durations)) if all_durations else 0.0
    return global_mean_duration

def duration_expected_time_per_game(df):
    dur = pd.to_numeric(df.get("duration"), errors="coerce")
    exp = pd.to_numeric(df.get("expected_duration"), errors="coerce")
    if isinstance(dur, pd.Series):
        dur = dur.replace([np.inf, -np.inf], np.nan)
        total_dur = float(dur[dur > 0].sum())
    else:
        total_dur = 0.0
    if isinstance(exp, pd.Series):
        exp = exp.replace([np.inf, -np.inf], np.nan)
        total_exp = float(exp.fillna(0).sum())
    else:
        total_exp = 0.0
    efficiency = total_exp / total_dur if total_dur > 0 else np.nan
    return total_dur, total_exp, efficiency

def order_duration_per_game(df, game_id):
    orders_df = calculations.load_orders(game_id)

    orders_started = len(df["order_id"].dropna().unique())
    orders_completed = 0
    durations_by_order = {}
    durations_by_complexity = {}
    
    for order in df["order_id"].dropna().unique():
        df_order = df[df["order_id"]==order]
        
        order_clean = str(order)
        if order_clean.startswith("order_"):
            order_clean = order_clean.replace("order_", "")
        
        try:
            order_id_int = int(order_clean)
        except (ValueError, TypeError):
            order_id_int = None
        
        complexity_match = None
        if order_id_int is not None:
            complexity_match = orders_df[orders_df["id"] == order_id_int]
        
        if complexity_match is None or complexity_match.empty:
            complexity_match = orders_df[orders_df["id"].astype(str) == order_clean]
        
        if not complexity_match.empty:
            complexity = complexity_match["complexity"].values[0]
        else:
            complexity = "UNKNOWN"
        
        first_row = df_order.iloc[0]
        last_row = df_order.iloc[-1]
        if last_row["ocel:activity"] == 'DELIVER' and last_row["machine_id"] == 'C-DS':
            orders_completed += 1
            duration = (
                pd.to_datetime(last_row["ocel:timestamp"])
                - pd.to_datetime(first_row["ocel:timestamp"])
            ).total_seconds()           
            durations_by_order[order] = {
                'duration': duration,
                'complexity': complexity
            }
            if complexity not in durations_by_complexity:
                durations_by_complexity[complexity] = []
            durations_by_complexity[complexity].append(duration)
    
    mean_duration_by_complexity = {}
    for complexity, durations in durations_by_complexity.items():
        mean_duration_by_complexity[complexity] = float(np.mean(durations)) if durations else 0.0
    
    return mean_duration_by_complexity, durations_by_order, orders_completed, orders_started

def availability_robots_per_game(df):
    robots = df["robot_id"].dropna().unique()
    availability_list = []

    for robot in robots:
        df_robot = df[df["robot_id"]==robot]
        if df_robot.empty:
            continue
        first_row = df_robot.iloc[0]
        last_row = df_robot.iloc[-1]
        dur = pd.to_numeric(df_robot.get("expected_duration"), errors="coerce")
        if isinstance(dur, pd.Series):
            dur = dur.replace([np.inf, -np.inf], np.nan)
            total_duration = float(dur[dur > 0].sum())
        else:
            total_duration = 0.0
        duration = (
                pd.to_datetime(last_row["ocel:timestamp"])
                - pd.to_datetime(first_row["ocel:timestamp"])
            ).total_seconds()  
        availability = total_duration / duration if duration > 0 else np.nan
        availability_list.append(availability)
        
    return availability_list

def availability_move_robots_per_game(df):
    robots = df["robot_id"].dropna().unique()
    allocation_efficiency_list = []

    for robot in robots:
        df_robot = df[(df["robot_id"] == robot) & (df["ocel:activity"].astype(str).str.upper() == "MOVE")]
        
        exdur = pd.to_numeric(df_robot.get("expected_duration"), errors="coerce")
        todur = pd.to_numeric(df_robot.get("duration"), errors="coerce")
        
        if isinstance(exdur, pd.Series):
            exdur = exdur.replace([np.inf, -np.inf], np.nan)
            expected_duration = float(exdur[exdur > 0].sum())
        else:
            expected_duration = 0.0
        
        if isinstance(todur, pd.Series):
            todur = todur.replace([np.inf, -np.inf], np.nan)
            total_duration = float(todur[todur > 0].sum())
        else:
            total_duration = 0.0

        ratio = (expected_duration / total_duration) if total_duration > 0 else np.nan
        allocation_efficiency_list.append(ratio)
    return allocation_efficiency_list

def get_sum_of_distances_per_game(df):
    if "distance_to_next" not in df.columns:
        return 0.0
    return df["distance_to_next"].sum()

def average_distance_between_machines_per_game(game_id):
    machines = calculations.load_machines(game_id)
    machine_names = machines["name"].tolist()
    machine_pairs = list(itertools.combinations(machine_names, 2))
    distances = []
    for a, b in machine_pairs:
        coord1 = machines.loc[machines["name"] == a, "coordinates"].values[0]
        coord2 = machines.loc[machines["name"] == b, "coordinates"].values[0]
        x1, y1 = coord1
        x2, y2 = coord2
        distance = math.dist((x1, y1), (x2, y2))
        distances.append(distance)
    if distances:
        avg_distance = sum(distances) / len(distances)
    else:
        avg_distance = 0
    return avg_distance

def average_distance_between_machines_sum_of_distances_ratio(df, game_id):
    average_distance = average_distance_between_machines_per_game(game_id)
    sum_of_distances = get_sum_of_distances_per_game(df) 
    ratio = sum_of_distances / average_distance if average_distance > 0 else 0.0
    return ratio

def station_visit_frequency(df):
    df_filtered = df[df["ocel:activity"] != "MOVE"]
    counts = df_filtered["machine_id"].value_counts()
    counts_dict = counts.to_dict()
    result = {str(k): int(v) for k, v in counts_dict.items()}
    return result

def station_visit_frequency_per_robot(df):
    df_filtered = df[df["ocel:activity"] != "MOVE"]
    df1 = df_filtered[df_filtered["robot_id"] == "robot_1"]
    df2 = df_filtered[df_filtered["robot_id"] == "robot_2"]
    df3 = df_filtered[df_filtered["robot_id"] == "robot_3"]

    def get_counts(d):
        c = d["machine_id"].value_counts().to_dict()
        return {str(k): int(v) for k, v in c.items()}

    return get_counts(df1), get_counts(df2), get_counts(df3)

def task_distribution_absolute(df):
    counts = df["ocel:activity"].value_counts()
    counts_dict = counts.to_dict()
    distribution = {str(k): int(v) for k, v in counts_dict.items()}
    return distribution

def task_distribution_absolute_per_robot(df):
    def get_dist(d, rid):
        c = d[d["robot_id"] == rid]["ocel:activity"].value_counts().to_dict()
        return {str(k): int(v) for k, v in c.items()}
        
    return get_dist(df, "robot_1"), get_dist(df, "robot_2"), get_dist(df, "robot_3")

def task_distribution_ratio(df):
    counts = df["ocel:activity"].value_counts()
    counts_dict = counts.to_dict()
    total_count = sum(counts_dict.values())
    distribution = {str(k): int(v) / total_count for k, v in counts_dict.items()}
    return distribution

def task_distribution_ratio_per_robot(df):
    def get_ratio(d, rid):
        c = d[d["robot_id"] == rid]["ocel:activity"].value_counts().to_dict()
        total = sum(c.values())
        return {str(k): int(v) / total for k, v in c.items()} if total > 0 else {}

    return get_ratio(df, "robot_1"), get_ratio(df, "robot_2"), get_ratio(df, "robot_3")

def get_kpis_per_game(path, game_id):
    df_game = pd.read_csv(path) 
    
    total_dur, total_exp, efficiency = duration_expected_time_per_game(df_game)
    mean_duration_by_complexity, durations_by_order, orders_completed, orders_started = order_duration_per_game(df_game, game_id)
    
    durations_only = [v['duration'] if isinstance(v, dict) else v for v in durations_by_order.values()]
    mean_order_duration = float(np.mean(durations_only)) if durations_only else None
    
    orders_open = orders_started - orders_completed
    
    global_mean_by_complexity = None
    global_mean_duration_order = None
    try:
        global_mean_by_complexity = mean_duration_by_complexity_all_games()
        global_mean_duration_order = mean_duration_order_all_games()
    except Exception as e:
        print(f"Warnung: Konnte globale Durchschnitte nicht berechnen: {e}", file=sys.stderr)
    
    mean_duration_ratio_to_global = None
    if mean_order_duration is not None and global_mean_duration_order is not None and global_mean_duration_order > 0:
        mean_duration_ratio_to_global = mean_order_duration / global_mean_duration_order
    
    formatted_durations_by_order = {}
    for order_id, order_data in durations_by_order.items():
        if isinstance(order_data, dict):
            order_duration = float(order_data['duration'])
            complexity = order_data['complexity']
            
            ratio_to_global = None
            if global_mean_by_complexity and complexity in global_mean_by_complexity:
                global_mean_for_complexity = global_mean_by_complexity[complexity]
                if global_mean_for_complexity and global_mean_for_complexity > 0:
                    ratio_to_global = order_duration / global_mean_for_complexity
            
            formatted_durations_by_order[order_id] = {
                'duration': order_duration,
                'complexity': complexity,
                'ratio_to_global_mean_by_complexity': ratio_to_global
            }
        else:
            order_duration = float(order_data)
            formatted_durations_by_order[order_id] = {
                'duration': order_duration,
                'ratio_to_global_mean_by_complexity': None 
            }
    
    total_points = None
    try:
        total_points = calculations.load_points(game_id)
    except Exception as e:
        print(f"Warnung: Konnte Points nicht laden: {e}", file=sys.stderr)
    
    availability_list = availability_robots_per_game(df_game)
    availability_move_list = availability_move_robots_per_game(df_game)
    
    sum_of_distances = get_sum_of_distances_per_game(df_game)
    average_distance = average_distance_between_machines_per_game(game_id) # Braucht nur ID
    ratio = average_distance_between_machines_sum_of_distances_ratio(df_game, game_id)
    
    station_visits = station_visit_frequency(df_game)
    station_visits1, station_visits2, station_visits3 = station_visit_frequency_per_robot(df_game)
    
    total_station_visits_sum = sum(station_visits.values()) if station_visits else 0
    visit_distribution_cv = calculate_cv(list(station_visits.values())) if station_visits else 0.0
    
    task_dist_absolute = task_distribution_absolute(df_game)
    task_dist_ratio = task_distribution_ratio(df_game)
    task_dist_abs_r1, task_dist_abs_r2, task_dist_abs_r3 = task_distribution_absolute_per_robot(df_game)
    task_dist_rat_r1, task_dist_rat_r2, task_dist_rat_r3 = task_distribution_ratio_per_robot(df_game)
    
    total_tasks = sum(task_dist_absolute.values()) if task_dist_absolute else 0
    move_count = task_dist_absolute.get("MOVE", 0) if task_dist_absolute else 0
    move_ratio = float(move_count / total_tasks) if total_tasks > 0 else None
    
    deliver_count = task_dist_absolute.get("DELIVER", 0) if task_dist_absolute else 0
    retrieve_count = task_dist_absolute.get("RETRIEVE", 0) if task_dist_absolute else 0
    retrieve_to_deliver_ratio = float(deliver_count / retrieve_count) if retrieve_count > 0 else None
    
    machine_util = machine_utilization_per_game(game_id)
    
    mean_velocity = compute_velocity_per_game(game_id)
    
    delivery_success_rate_percentage = None
    if orders_started > 0:
        delivery_success_rate_percentage = float((orders_completed / orders_started) * 100)
    
    results = {
        'performance': {
            'score': int(total_points) if total_points is not None else 0,
            'delivery_success_rate': delivery_success_rate_percentage,
            'overall_efficiency': float(efficiency) if not pd.isna(efficiency) else None,
            'total_duration_seconds': total_dur,
            'total_expected_duration_seconds': total_exp,
            'average_velocity': {
                'mean_speed': mean_velocity
            },
            'task_ratios': {
                'move_ratio': round(move_ratio, 2) if move_ratio is not None else None,
                'retrieve_to_deliver_ratio': round(retrieve_to_deliver_ratio, 2) if retrieve_to_deliver_ratio is not None else None
            }
        },
        'orders': {
            'summary': {
                'mean_duration_seconds': mean_order_duration,
                'mean_duration_ratio_to_global': mean_duration_ratio_to_global,
                'total_started': orders_started,
                'total_completed': orders_completed,
                'total_open': orders_open
            },
            'by_order': formatted_durations_by_order,
            'by_complexity': mean_duration_by_complexity
        },
        'robots': {
            'availability': {
                'robots': [float(v) if not pd.isna(v) else None for v in availability_list],
                'mean': float(np.mean([v for v in availability_list if not pd.isna(v)])) if availability_list else None
            },
            'movement_availability': {
                'robots': [float(v) if not pd.isna(v) else None for v in availability_move_list],
                'mean': float(np.mean([v for v in availability_move_list if not pd.isna(v)])) if availability_move_list else None
            },
            'distances': {
                'sum_of_distances': sum_of_distances,
                'average_distance': average_distance,
                'ratio': ratio
            },
            'task_distribution': {
                'absolute': task_dist_absolute,
                'ratio': task_dist_ratio,
                'by_robot': {
                    'robot_1': {
                        'absolute': task_dist_abs_r1,
                        'ratio': task_dist_rat_r1
                    },
                    'robot_2': {
                        'absolute': task_dist_abs_r2,
                        'ratio': task_dist_rat_r2
                    },
                    'robot_3': {
                        'absolute': task_dist_abs_r3,
                        'ratio': task_dist_rat_r3
                    }
                }
            }
        },
        'machines': {
            'by_count': {
                'utilization': machine_util.get('by_count', {}).get('utilization'),
                'state_counts': machine_util.get('by_count', {}).get('state_counts'),
                'working_percentage': machine_util.get('by_count', {}).get('working_percentage'),
                'idle_percentage': machine_util.get('by_count', {}).get('idle_percentage'),
                'down_percentage': machine_util.get('by_count', {}).get('down_percentage'),
                'total_snapshots': machine_util.get('by_count', {}).get('total_snapshots')
            },
            'by_duration': {
                'utilization': machine_util.get('by_duration', {}).get('utilization'),
                'working_percentage': machine_util.get('by_duration', {}).get('working_percentage'),
                'idle_percentage': machine_util.get('by_duration', {}).get('idle_percentage'),
                'down_percentage': machine_util.get('by_duration', {}).get('down_percentage'),
                'total_duration_seconds': machine_util.get('by_duration', {}).get('total_duration_seconds'),
                'working_duration_seconds': machine_util.get('by_duration', {}).get('working_duration_seconds'),
                'idle_duration_seconds': machine_util.get('by_duration', {}).get('idle_duration_seconds'),
                'down_duration_seconds': machine_util.get('by_duration', {}).get('down_duration_seconds'),
                'state_durations': machine_util.get('by_duration', {}).get('state_durations')
            },
            'station_visits': {
                'total': station_visits,
                'sum': total_station_visits_sum,
                'by_robot': {
                    'robot_1': station_visits1,
                    'robot_2': station_visits2,
                    'robot_3': station_visits3
                }
            },
            'visit_distribution_cv': visit_distribution_cv
        }
    }

    return results

def compute_velocity_per_game(game_id):
    import glob
    pattern = os.path.join(constants.KPI_CALC_OUT_DIRECTORY, f"*game_{game_id}.csv")
    enriched_files = glob.glob(pattern)
    if not enriched_files:
        return None
    dfs = []
    for file_path in enriched_files:
        try:
            df = pd.read_csv(file_path, low_memory=False)
            if not df.empty:
                dfs.append(df)
        except Exception as e:
            print(f"Warnung: Konnte Datei {file_path} nicht laden: {e}", file=sys.stderr)
            continue
    if not dfs:
        return None
    df_all = pd.concat(dfs, ignore_index=True)
    if df_all.empty:
        return None
    dist = pd.to_numeric(df_all.get('distance_to_next'), errors='coerce')
    dur = pd.to_numeric(df_all.get('duration'), errors='coerce')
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
    return None

def machine_utilization_per_game(game_id):
    import os
    import pandas as pd
    import numpy as np

    transformed_files = os.listdir(constants.TRANSFORMED_DIRECTORY)
    machine_files = [f for f in transformed_files if f.startswith("machine_history") and f.endswith(".csv")]

    if not machine_files:
        raise FileNotFoundError("No machine_history*.csv file found")

    file_path = os.path.join(constants.TRANSFORMED_DIRECTORY, machine_files[0])
    df = pd.read_csv(file_path, sep="|", low_memory=False)
    
    df = df[df["game_id"] == game_id].copy()

    if df.empty:
        return {"by_count": {}, "by_duration": {}}

    working_states = ["PROCESSING", "PREPARED", "PROCESSED"]
    idle_states = ["IDLE", "WAIT-IDLE", "READY-AT-OUTPUT"]
    down_states = ["DOWN"]

    state_counts = df["state"].value_counts()
    
    def get_cnt(s_list):
        return sum(state_counts.get(s, 0) for s in s_list)

    working_count = get_cnt(working_states)
    idle_count = get_cnt(idle_states)
    down_count = get_cnt(down_states)
    total_count = working_count + idle_count + down_count
    
    utilization_count = working_count / max((working_count + idle_count), 1)

    df.sort_values(by=['name', 'game_time'], inplace=True)
    df['game_time'] = pd.to_numeric(df['game_time'], errors='coerce').fillna(0.0)
    max_game_time = df['game_time'].max()
    df['next_time'] = df.groupby('name')['game_time'].shift(-1)
    df['next_time'] = df['next_time'].fillna(max_game_time)
    df['duration'] = df['next_time'] - df['game_time']
    df = df[df['duration'] >= 0]

    state_durations_series = df.groupby('state')['duration'].sum()
    state_durations = state_durations_series.to_dict()

    working_duration = sum(state_durations.get(s, 0.0) for s in working_states)
    idle_duration = sum(state_durations.get(s, 0.0) for s in idle_states)
    down_duration = sum(state_durations.get(s, 0.0) for s in down_states)
    
    total_duration = working_duration + idle_duration + down_duration
    denom_util = working_duration + idle_duration
    utilization_duration = working_duration / denom_util if denom_util > 0 else 0.0

    return {
        "by_count": {
            "utilization": utilization_count,
            "state_counts": state_counts.to_dict(),
            "working_percentage": working_count / total_count if total_count > 0 else 0,
            "idle_percentage": idle_count / total_count if total_count > 0 else 0,
            "down_percentage": down_count / total_count if total_count > 0 else 0,
            "total_snapshots": int(total_count)
        },
        "by_duration": {
            "utilization": utilization_duration,
            "working_percentage": working_duration / total_duration if total_duration > 0 else 0,
            "idle_percentage": idle_duration / total_duration if total_duration > 0 else 0,
            "down_percentage": down_duration / total_duration if total_duration > 0 else 0,
            "total_duration_seconds": float(total_duration),
            "working_duration_seconds": float(working_duration),
            "idle_duration_seconds": float(idle_duration),
            "down_duration_seconds": float(down_duration),
            "state_durations": {str(k): float(v) for k, v in state_durations.items()}
        }
    }

if __name__ == "__main__":
    import sys
    import json
    
    game_id = None
    
    for arg in reversed(sys.argv):
        if arg not in ['-m', 'ocel.derive_kpis'] and not arg.endswith('.py') and not arg.endswith('python3') and not arg.endswith('python') and not '/python' in arg:
            game_id = arg
            break
    
    if not game_id:
        game_id = "config_6_event_log_game_66f34151fa25e086423f6cf6"
        if os.environ.get('DEBUG') == '1':
            print(f"[DEBUG] No game_id provided, using fallback: {game_id}", file=sys.stderr)
    else:
        if os.environ.get('DEBUG') == '1':
            print(f"[DEBUG] Received game_id: {game_id}", file=sys.stderr)
    
    if game_id.startswith("config_6_event_log_game_"):
        filename = game_id + ".csv"
    else:
        filename = "config_6_event_log_game_" + game_id + ".csv"
    
    path = os.path.join(constants.KPI_CALC_OUT_WITH_EXPECTED_DIRECTORY, filename)
    
    if not os.path.exists(path):
        error_result = {
            'status': 'error',
            'message': f"CSV file not found: {path}. Please run calculations first for game_id: {game_id}",
            'game_id': game_id,
            'suggestion': 'Run /api/generateCalculations first to create the required CSV file'
        }
        print(json.dumps(error_result), file=sys.stderr)
        sys.exit(1)
    
    try:
        result = get_kpis_per_game(path, game_id)
        result['game_id'] = game_id
        result['status'] = 'success'
        print(json.dumps(result))
    except Exception as e:
        error_result = {
            'status': 'error',
            'message': str(e),
            'game_id': game_id
        }
        print(json.dumps(error_result), file=sys.stderr)  
        sys.exit(1)