"""
transform_data.py.

This script contains functions to transform RCLL game report data into the desired format for event log extraction.
"""

import ast
import os
import re
from datetime import datetime

import pandas as pd
from pandas import json_normalize
from pymongo import MongoClient
from ocel.config import OCEL_CONFIG_6

from ocel.constants import TRANSFORMED_DIRECTORY

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def transform_entry(entry):
    """
    Apply transformations to raw data entry.

    :param entry: string value.
    :return: transformed string value.
    """
    entry = entry.replace('"', '\\"')
    entry = re.sub(r"datetime\.datetime\((.*?)\)", r'"\1"', entry)
    entry = entry.replace("'", '"')
    return entry


def parse_list(x):
    """
    Convert string of list to actual list and handle NaN values.

    :param x:
    :return:
    """
    if pd.isna(x):
        return []
    try:
        return ast.literal_eval(x)
    except ValueError:
        return []  # Return an empty list if there's a value error in conversion
    except SyntaxError:
        return []  # Return an empty list if the string is not properly formatted


def extract_dict(x):
    """
    Extract the first dictionary from a list in a cell, or return an empty dict if the list is empty.

    :param x: list o
    :return:
    """
    if isinstance(x, list) and x:
        return x[0]
    else:
        return {}


def normalize_df(df, column_name):
    """
    Create normalized DF from given DF column.

    :param df: Dataframe that contains JSON values in the given column rows.
    :param column_name: String of column name.
    :return: Normalized dataframe.
    """
    df = df[[column_name]]
    # Apply this function to every cell
    df = df.apply(lambda x: x.apply(parse_list))

    # Apply the function to each cell in the DataFrame
    transformed_df = df.apply(lambda x: x.apply(extract_dict))

    # Now, use json_normalize to expand the dictionaries into separate columns if not already expanded
    normalized_df = transformed_df.apply(
        lambda row: json_normalize(row).iloc[0] if not row.empty else {}, axis=1
    )

    # Rename column to mention the origin mongoDB document.
    prefix = column_name + "."
    normalized_df.rename(
        columns={col: prefix + col for col in normalized_df.columns}, inplace=True
    )

    return normalized_df


def transform_data(df):
    """
    Create transformed data dataframe from a game_report collection excerpt from mongoDB.

    :param df: Raw data dataframe.
    :return: Transformed data dataframe.
    """
    df = df[
        [
            "start-timestamp",
            "start-time",
            "end-time",
            "points",
            "orders",
            "total-points",
            "agent-task-history",
            "robot-pose-history",
            "workpiece-history",
        ]
    ]

    df_1 = df["start-timestamp"]
    df_2 = df["start-time"]
    df_3 = df["end-time"]
    df_4 = df["total-points"]
    df_5 = normalize_df(df, "points")
    df_6 = normalize_df(df, "agent-task-history")
    df_7 = normalize_df(df, "robot-pose-history")
    df_8 = normalize_df(df, "workpiece-history")
    df_9 = normalize_df(df, "orders")
    result_df = pd.concat(
        [df_1, df_2, df_3, df_4, df_5, df_6, df_7, df_8, df_9], axis=1
    )

    # Remove empty or duplicate columns.
    result_df = result_df.drop(
        [
            "agent-task-history.base-color",
            "agent-task-history.cap-color",
            "agent-task-history.ring-color",
            "agent-task-history.workpiece-name",
            "points.game_time",
            "points.order",
            "points.product_step",
            "robot-pose-history.robot-id",
            "robot-pose-history.task-id",
            "robot-pose-history.team-color",
            "robot-pose-history.time",
        ],
        axis=1,
    )

    # Remove the last 2 rows that give the end result.
    result_df = result_df.iloc[:-2]

    return result_df


def get_mongodb_connection():
    """
    Connect to MongoDB and return game_report collection.
    
    :return: MongoDB collection object.
    """
    db_url = os.getenv("DB_URL")
    db_name = os.getenv("DB_NAME")
    
    if not db_url:
        raise ValueError("DB_URL environment variable is not set. Please set it in your .env file.")
    if not db_name:
        raise ValueError("DB_NAME environment variable is not set. Please set it in your .env file.")
    
    client = MongoClient(db_url)
    db = client[db_name]
    collection = db["game_report"]
    return collection


def explode_data(df, timestamp_column, data_column):
    """
    Explode data from a game_report collection excerpt from mongoDB.
    Works with both CSV string data and MongoDB object data.

    :param df: Raw data dataframe.
    :param timestamp_column: String of column name.
    :param data_column: String of column name.
    :return: Exploded data dataframe.
    """
    df = df[[timestamp_column, data_column]].copy()
    df = df.dropna(how="any")
    
    # Check if data is already a list/dict (from MongoDB) or string (from CSV)
    def process_data_value(x):
        if isinstance(x, (list, dict)):
            # Already a Python object from MongoDB
            return x
        elif isinstance(x, str):
            # String from CSV, needs parsing
            if x == "[]" or x.strip() == "":
                return []
            # Apply transformations for string data
            x = transform_entry(x)
            return parse_list(x)
        else:
            # Try to convert to string and parse
            return parse_list(str(x))
    
    # Process the data column
    df[data_column] = df[data_column].apply(process_data_value)
    
    # Remove rows where the value is an empty list
    df = df[df[data_column].apply(lambda x: len(x) > 0 if isinstance(x, list) else False)]

    # Explode the list of dictionaries into separate rows.
    df_exploded = df.explode(data_column).reset_index(drop=True)

    # Normalize the dictionary column into separate columns.
    # If data_column contains dictionaries, json_normalize will work directly
    df_normalized = pd.json_normalize(df_exploded[data_column])

    # Combine the timestamp column with the normalized data. Fall back to empty df if dimensions mismatch.
    try:
        final_df = pd.concat([df_exploded[timestamp_column], df_normalized], axis=1)
    except ValueError:
        # Return empty DataFrame so caller can continue processing other tables
        return pd.DataFrame()

    final_df = final_df.iloc[:, 1:]
    final_df = final_df.astype(str)
    final_df.drop_duplicates(inplace=True)

    return final_df


def prepare_raw_data():
    """
    Prepare raw data for event log extraction.
    Reads data directly from MongoDB instead of CSV files.

    :return: None. Transformed data saved as CSV in Transformed Directory.
    """
    agent_task_history_df = pd.DataFrame()
    machine_history_df = pd.DataFrame()
    machines_df = pd.DataFrame()
    orders_df = pd.DataFrame()
    points_df = pd.DataFrame()
    ring_specs_df = pd.DataFrame()
    robot_history_df = pd.DataFrame()
    shelf_slot_history_df = pd.DataFrame()
    workpiece_history_df = pd.DataFrame()
    robot_history_df = pd.DataFrame()

    collection = get_mongodb_connection()
    
    cursor = collection.find({
        "gamestate.game_time": {"$gte": 1200}
    }).sort("start_time", -1)
    
    documents = list(cursor)
    
    if not documents:
        print("No game reports found in MongoDB matching criteria (game_time >= 1200)")
        return
    
    game_report_df = pd.DataFrame(documents)
    
    if "_id" in game_report_df.columns:
        game_report_df["_id"] = game_report_df["_id"].astype(str)
    
    if "start_time" in game_report_df.columns and len(game_report_df) > 0:
        latest_start_time = game_report_df["start_time"].max()
        if isinstance(latest_start_time, datetime):
            latest_date_string = latest_start_time.strftime("%Y_%m_%d_%H_%M_%S")
        else:
            latest_date_string = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
    else:
        latest_date_string = datetime.now().strftime("%Y_%m_%d_%H_%M_%S")
    
    game_report_df = game_report_df.reset_index(drop=True)

    os.makedirs(TRANSFORMED_DIRECTORY, exist_ok=True)

    for index, row in game_report_df.iterrows():
        row_df = pd.DataFrame([row])
        game_id = row["_id"]
        
        try:
            agent_task_history_df_game = pd.DataFrame()
            if "agent_task_history" in row_df.columns:
                agent_task_data = row_df["agent_task_history"].iloc[0] if len(row_df) > 0 else None
                if agent_task_data is not None:
                    if isinstance(agent_task_data, list) and len(agent_task_data) > 0:
                        agent_task_history_df_game = explode_data(
                            row_df, "start_time", "agent_task_history"
                        )
                        print(f"  ✓ agent_task_history für Game {game_id}: {len(agent_task_history_df_game)} Einträge")
                    elif isinstance(agent_task_data, dict):
                        agent_task_history_df_game = explode_data(
                            row_df, "start_time", "agent_task_history"
                        )
                        print(f"  ✓ agent_task_history für Game {game_id}: {len(agent_task_history_df_game)} Einträge")
                    else:
                        print(f"  ⚠ agent_task_history für Game {game_id} ist leer oder None")
                else:
                    print(f"  ⚠ agent_task_history für Game {game_id} ist None")
            else:
                print(f"  ⚠ agent_task_history Feld nicht gefunden für Game {game_id}")
            
            machine_history_df_game = explode_data(row_df, "start_time", "machine_history")
            machines_df_game = explode_data(row_df, "start_time", "machines")
            orders_df_game = explode_data(row_df, "start_time", "orders")
            points_df_game = explode_data(row_df, "start_time", "points")
            ring_specs_df_game = explode_data(row_df, "start_time", "ring_specs")
            robot_history_df_game = explode_data(row_df, "start_time", "robot_history")
            shelf_slot_history_df_game = explode_data(
                row_df, "start_time", "shelf_slot_history"
            )
            
            if not shelf_slot_history_df_game.empty and "time" in shelf_slot_history_df_game.columns:
                def normalize_time_field(time_value):
                    """Convert time field to old format: '2024, 7, 14, 13, 19, 41, 766'"""
                    if pd.isna(time_value):
                        return time_value
                    if isinstance(time_value, datetime):
                        return f"{time_value.year}, {time_value.month}, {time_value.day}, {time_value.hour}, {time_value.minute}, {time_value.second}, {time_value.microsecond // 1000}"
                    elif isinstance(time_value, str):
                        try:
                            if "T" in time_value or ("-" in time_value and ":" in time_value):
                                time_value_clean = time_value.replace("Z", "")
                                if "T" in time_value_clean:
                                    dt = datetime.fromisoformat(time_value_clean)
                                else:
                                    try:
                                        dt = datetime.strptime(time_value_clean, "%Y-%m-%d %H:%M:%S.%f")
                                    except:
                                        dt = datetime.strptime(time_value_clean, "%Y-%m-%d %H:%M:%S")
                            else:
                                return time_value
                            return f"{dt.year}, {dt.month}, {dt.day}, {dt.hour}, {dt.minute}, {dt.second}, {dt.microsecond // 1000}"
                        except:
                            return time_value
                    else:
                        return time_value
                
                shelf_slot_history_df_game["time"] = shelf_slot_history_df_game["time"].apply(normalize_time_field)
            
            workpiece_history_df_game = explode_data(
                row_df, "start_time", "workpiece_history"
            )

            if not agent_task_history_df_game.empty:
                if "team_color" in agent_task_history_df_game.columns:
                    before_filter = len(agent_task_history_df_game)
                    agent_task_history_df_game = agent_task_history_df_game[
                        agent_task_history_df_game["team_color"] == "CYAN"
                    ]
                    after_filter = len(agent_task_history_df_game)
                    if before_filter > after_filter:
                        print(f"  → Gefiltert: {before_filter} → {after_filter} Einträge (nur CYAN)")
                else:
                    print(f"  ⚠ agent_task_history hat keine 'team_color' Spalte - keine Filterung")
            machine_history_df_game = machine_history_df_game[
                machine_history_df_game["name"].str.startswith("C")
            ]
            machines_df_game = machines_df_game[machines_df_game["team"] == "CYAN"]
            points_df_game = points_df_game[points_df_game["team"] == "CYAN"]
            robot_history_df_game = robot_history_df_game[
                robot_history_df_game["team_color"] == "CYAN"
            ]  
            if not shelf_slot_history_df_game.empty and "name" in shelf_slot_history_df_game.columns:
                shelf_slot_history_df_game = shelf_slot_history_df_game[
                    shelf_slot_history_df_game["name"].str.startswith("C")
                ]
            else:
                shelf_slot_history_df_game = pd.DataFrame()
            workpiece_history_df_game = workpiece_history_df_game[
                workpiece_history_df_game["team"] != "MAGENTA"
            ]

            if not agent_task_history_df_game.empty:
                agent_task_history_df_game["game_id"] = game_id
            machine_history_df_game["game_id"] = game_id
            machines_df_game["game_id"] = game_id
            orders_df_game["game_id"] = game_id
            points_df_game["game_id"] = game_id
            ring_specs_df_game["game_id"] = game_id
            robot_history_df_game["game_id"] = game_id
            shelf_slot_history_df_game["game_id"] = game_id
            workpiece_history_df_game["game_id"] = game_id

            if not agent_task_history_df_game.empty:
                agent_task_history_df = pd.concat(
                    [agent_task_history_df, agent_task_history_df_game], ignore_index=True
                )
            machine_history_df = pd.concat(
                [machine_history_df, machine_history_df_game], ignore_index=True
            )
            machines_df = pd.concat([machines_df, machines_df_game], ignore_index=True)
            orders_df = pd.concat([orders_df, orders_df_game], ignore_index=True)
            points_df = pd.concat([points_df, points_df_game], ignore_index=True)
            ring_specs_df = pd.concat(
                [ring_specs_df, ring_specs_df_game], ignore_index=True
            )
            robot_history_df = pd.concat(
                [robot_history_df, robot_history_df_game], ignore_index=True
            )
            shelf_slot_history_df = pd.concat(
                [shelf_slot_history_df, shelf_slot_history_df_game], ignore_index=True
            )
            workpiece_history_df = pd.concat(
                [workpiece_history_df, workpiece_history_df_game], ignore_index=True
            )
            robot_history_df = pd.concat([robot_history_df, robot_history_df_game], ignore_index=True)
            
        except Exception as e:
            print(f" Error processing game {game_id}: {str(e)}")
            import traceback
            traceback.print_exc()
            continue

    agent_task_history_file_name = "agent_task_history_" + latest_date_string + ".csv"
    machine_history_file_name = "machine_history_" + latest_date_string + ".csv"
    machines_file_name = "machines_" + latest_date_string + ".csv"
    orders_file_name = "orders_" + latest_date_string + ".csv"
    points_file_name = "points_" + latest_date_string + ".csv"
    ring_specs_file_name = "ring_specs_" + latest_date_string + ".csv"
    robot_history_file_name = "robot_history_" + latest_date_string + ".csv"
    shelf_slot_history_file_name = "shelf_slot_history_" + latest_date_string + ".csv"
    workpiece_history_file_name = "workpiece_history_" + latest_date_string + ".csv"
    robot_history_file_name = "robot_history_" + latest_date_string + ".csv"

    agent_task_history_path = os.path.join(
        TRANSFORMED_DIRECTORY, agent_task_history_file_name
    )
    machine_history_path = os.path.join(
        TRANSFORMED_DIRECTORY, machine_history_file_name
    )
    machines_path = os.path.join(TRANSFORMED_DIRECTORY, machines_file_name)
    orders_path = os.path.join(TRANSFORMED_DIRECTORY, orders_file_name)
    points_path = os.path.join(TRANSFORMED_DIRECTORY, points_file_name)
    ring_specs_path = os.path.join(TRANSFORMED_DIRECTORY, ring_specs_file_name)
    robot_history_path = os.path.join(TRANSFORMED_DIRECTORY, robot_history_file_name)
    shelf_slot_history_path = os.path.join(
        TRANSFORMED_DIRECTORY, shelf_slot_history_file_name
    )
    workpiece_history_path = os.path.join(
        TRANSFORMED_DIRECTORY, workpiece_history_file_name
    )
    robot_history_path = os.path.join(TRANSFORMED_DIRECTORY, robot_history_file_name)
    # Only save agent_task_history if it has data
    if not agent_task_history_df.empty:
        agent_task_history_df.to_csv(agent_task_history_path, sep="|", index=False)
    machine_history_df.to_csv(machine_history_path, sep="|", index=False)
    machines_df.to_csv(machines_path, sep="|", index=False)
    orders_df.to_csv(orders_path, sep="|", index=False)
    points_df.to_csv(points_path, sep="|", index=False)
    ring_specs_df.to_csv(ring_specs_path, sep="|", index=False)
    robot_history_df.to_csv(robot_history_path, sep="|", index=False)
    shelf_slot_history_df.to_csv(shelf_slot_history_path, sep="|", index=False)
    workpiece_history_df.to_csv(workpiece_history_path, sep="|", index=False)
    robot_history_df.to_csv(robot_history_path, sep="|", index=False)


def transform_data_for_all_games(config_id="config_6", object_type_list=None):
    """
    Generate OCEL files for all games in MongoDB.
    
    :param config_id: Configuration ID for naming output files.
    :param object_type_list: List of object types. If None, uses OCEL_CONFIG_6.
    :return: Dictionary with status and information about generated files.
    """
    if object_type_list is None:
        object_type_list = OCEL_CONFIG_6
    
    try:
        prepare_raw_data()
        
        return {
            "status": "success",
            "message": "OCEL files generated successfully for all games"
        }
    except Exception as e:
        error_msg = f"Error generating OCEL: {str(e)}"
        print(f" {error_msg}")
        return {
            "status": "error",
            "message": error_msg
        }


if __name__ == "__main__":
    prepare_raw_data()
