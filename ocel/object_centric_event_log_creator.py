"""
object_centric_event_log_creator.py.

This script contains functions to create an object centric event log from transformed RCLL game report data.
"""

import ast
import json
import os
from collections import defaultdict
from datetime import datetime, timedelta
from ocel.config import OCEL_CONFIG_6

import numpy as np
import pandas as pd
import pm4py

from ocel.config import CONFIG_DICT
from ocel.constants import (OBJECT_CENTRIC_EVENT_LOG_DIRECTORY,
                                         TRANSFORMED_DIRECTORY)
from ocel.object_types import combine_object_types
from ocel.objects import create_objects
from ocel.utils import (add_second_to_time_string, get_unique_dict_list, validate_jsonocel)

def create_ocel_rows(row):
    """
    Convert a row from a traditional event log into a list of tuples suitable for OCEL.

    :param row: A pandas Series object representing a row in the traditional event log.
    :return: A list of tuples where each tuple contains the activity, formatted timestamp, and an object ID.
    """
    activity = row["activity"]
    datetime_object = datetime.strptime(row["timestamp"], "%Y-%m-%d %H:%M:%S.%f")
    datetime_string = datetime_object.strftime("%Y-%m-%dT%H:%M:%S")
    timestamp = datetime_string
    objects = row[["object_id_1", "object_id_2", "object_id_3"]].dropna().tolist()
    return [(activity, timestamp, obj) for obj in objects]


def convert_event_log_to_ocel(
    event_log_df,
    activity_column,
    timestamp_column,
    object_id_1_column,
    object_id_2_column,
    object_id_3_column,
):
    """
    Convert a traditional event log into an OCEL event log and save it as a CSV file.

    :param event_log_df: pandas dataframe of traditional event log.
    :param activity_column: String of activity column name.
    :param timestamp_column: String of timestamp column name.
    :param object_id_1_column: String of object ID 1 column name.
    :param object_id_2_column: String of object ID 2 column name.
    :param object_id_3_column: String of object ID 3 column name.
    :return: None.
    """
    event_log_df = event_log_df.rename(
        columns={
            activity_column: "activity",
            timestamp_column: "timestamp",
            object_id_1_column: "object_id_1",
            object_id_2_column: "object_id_2",
            object_id_3_column: "object_id_3",
        }
    )

    for column in event_log_df:
        event_log_df[column] = event_log_df[column].replace("", np.nan)
        event_log_df[column] = event_log_df[column].replace("nil", np.nan)
    event_log_df = event_log_df.dropna(how="any")
    event_log_df = event_log_df.astype(str)

    # Apply the helper function to each row and flatten the result
    ocel_rows = event_log_df.apply(create_ocel_rows, axis=1).explode().tolist()

    # Convert to DataFrame
    ocel_df = pd.DataFrame(
        ocel_rows, columns=["ocel:activity", "ocel:timestamp", "ocel:oid"]
    )

    # Save the OCEL CSV
    ocel_csv_path = "ocel.csv"
    ocel_df.to_csv(ocel_csv_path, sep="|", index=False)


def create_jsonocel(df, activity_column, timestamp_column, file_path):
    """
    Create JSON OCEL from transformed RCLL game report data.

    :param df: pandas dataframe.
    :param activity_column: String of activity column name.
    :param timestamp_column: String of timestamp column name.
    :param file_path: File path where JSON OCEL will be saved.
    :return: None.
    """
    df = df.rename(
        columns={
            activity_column: "activity",
            timestamp_column: "timestamp",
            "agent-task-history.robot-id": "object_id_1",
            "workpiece-history.at-machine": "object_id_2",
            "workpiece-history.name": "object_id_3",
        }
    )

    df["activity"] = df["activity"].replace("", np.nan)
    df["object_id_2"] = df["object_id_2"].replace("nil", np.nan)
    df = df.dropna(subset=["activity", "object_id_2"], how="any")

    df["object_id_1"] = df["object_id_1"].astype(str)

    ocel = {
        "ocel:global-event": {"ocel:activity": "__INVALID__"},
        "ocel:global-object": {"ocel:type": "__INVALID__"},
        "ocel:global-log": {
            "ocel:version": "1.0",
            "ocel:ordering": "timestamp",
            "ocel:attribute-names": ["activity", "timestamp"],
            "ocel:object-types": ["object_id_1", "object_id_2", "object_id_3"],
        },
        "ocel:events": {},
        "ocel:objects": {},
    }

    events = {}
    objects = defaultdict(lambda: {"ocel:type": None, "ocel:ovmap": {}})

    for idx, row in df.iterrows():
        event_id = str(idx + 1)
        datetime_object = datetime.strptime(row["timestamp"], "%Y-%m-%d %H:%M:%S.%f")
        datetime_string = datetime_object.strftime("%Y-%m-%dT%H:%M:%S")
        events[event_id] = {
            "ocel:activity": row["activity"],
            "ocel:timestamp": datetime_string,
            "ocel:omap": [],
            "ocel:vmap": {},
        }
        for obj_col in ["object_id_1", "object_id_2", "object_id_3"]:
            obj_id = row[obj_col]
            if pd.notna(obj_id):
                events[event_id]["ocel:omap"].append(obj_id)
                objects[obj_id]["ocel:type"] = obj_col
                # Add more attributes to objects if needed

    ocel["ocel:events"] = events
    ocel["ocel:objects"] = dict(objects)

    with open(file_path, "w") as f:
        json.dump(ocel, f, indent=4)

def ocel_graph(ocel, file_path=None):
    """
    Visualise OCEL as an object interaction graph and optionally save it as a PDF.

    :param ocel: Object-centric event log object.
    :param file_path: File path and name where graph will be saved as a PDF.
    :return: None
    """
    ocel_object_graph = pm4py.discover_objects_graph(
        ocel, graph_type="object_interaction"
    )
    pm4py.view_object_graph(ocel, ocel_object_graph, format="svg")
    if file_path:
        pm4py.save_vis_object_graph(ocel, ocel_object_graph, file_path + ".pdf")

def ocel_dfg(ocel, file_path=None):
    """
    Discover and visualise object-centric directly-follows multigraph. Optionally save it as a PNG.

    :param ocel: Object-centric event log object.
    :param file_path: File path and name where graph will be saved as a PNG.
    :return: None.
    """
    ocdfg_graph = pm4py.discover_ocdfg(ocel)
    pm4py.view_ocdfg(ocdfg_graph, annotation="frequency", format="svg")
    if file_path:
        pm4py.save_vis_ocdfg(ocdfg_graph, file_path + ".png", annotation="frequency")

def init_event_types(object_type_list):
    """
    Initialise eventTypes for JSONOCEL 2.0.

    :return: eventTypes string.
    """
    move_event = {
        "name": "MOVE",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "waypoint", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }
    retrieve_event = {
        "name": "RETRIEVE",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "workpiece_id", "type": "string"},
            {"name": "machine_id", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }
    deliver_event = {
        "name": "DELIVER",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "workpiece_id", "type": "string"},
            {"name": "machine_id", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }
    base_event = {
        "name": "Add Base",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "workpiece_id", "type": "string"},
            {"name": "machine_id", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }
    ring_1_event = {
        "name": "Add Ring 1",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "workpiece_id", "type": "string"},
            {"name": "machine_id", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }
    ring_2_event = {
        "name": "Add Ring 2",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "workpiece_id", "type": "string"},
            {"name": "machine_id", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }
    ring_3_event = {
        "name": "Add Ring 3",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "workpiece_id", "type": "string"},
            {"name": "machine_id", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }
    cap_event = {
        "name": "Add Cap",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "workpiece_id", "type": "string"},
            {"name": "machine_id", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }
    material_base_event = {
        "name": "Add Material Base",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "workpiece_id", "type": "string"},
            {"name": "machine_id", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }
    material_ring_event = {
        "name": "Add Material Ring",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "workpiece_id", "type": "string"},
            {"name": "machine_id", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }
    material_cap_event = {
        "name": "Add Material Cap",
        "attributes": [
            {"name": "robot_id", "type": "string"},
            {"name": "task_id", "type": "integer"},
            {"name": "order_id", "type": "string"},
            {"name": "workpiece_id", "type": "string"},
            {"name": "machine_id", "type": "string"},
            {"name": "pose", "type": "string"},
            {"name": "state", "type": "string"},
        ],
    }

    event_types = [move_event, retrieve_event, deliver_event]

    if "workpiece_state" in object_type_list:
        event_types.extend(
            [base_event, ring_1_event, ring_2_event, ring_3_event, cap_event]
        )
    if "workpiece_material" in object_type_list:
        event_types.extend(
            [material_base_event, material_ring_event, material_cap_event]
        )

    return event_types

def init_object_types():
    """
    Initialise objectTypes for JSONOCEL 2.0.

    :return: objectTypes string.
    """
    object_types = [
        {"name": "robot", "attributes": [{"name": "robot_id", "type": "string"}]},
        {
            "name": "machine",
            "attributes": [
                {"name": "machine_id", "type": "string"},
                {"name": "type", "type": "string"},
                {"name": "available_colors", "type": "string"},
                {"name": "shelf_slot_content", "type": "string"},
                # {"name": "shelf", "type": "integer"},
                # {"name": "slot", "type": "integer"},
                # {"name": "content", "type": "string"},
            ],
        },
        {
            "name": "workpiece",
            "attributes": [
                {"name": "workpiece_id", "type": "string"},
                {"name": "base_color", "type": "string"},
                {"name": "ring_colors", "type": "string"},
                {"name": "cap_color", "type": "string"},
            ],
        },
        {
            "name": "order",
            "attributes": [
                {"name": "order_id", "type": "string"},
                {"name": "base_color", "type": "string"},
                {"name": "ring_colors", "type": "string"},
                {"name": "cap_color", "type": "string"},
                {"name": "quantity_requested", "type": "integer"},
            ],
        },
    ]

    return object_types

def create_event_attributes(row):
    """
    Create event attributes for events key in JSONOCEL 2.0.

    :param row: Pandas series of dataframe row.
    :return: event_attributes list.
    """
    attributes = []
    if not pd.isna(row["robot_id"]):
        attribute = {"name": "robot_id", "value": "robot_" + str(row["robot_id"])}
        attributes.append(attribute)
    if not pd.isna(row["task_id"]):
        attribute = {"name": "task_id", "value": row["task_id"]}
        attributes.append(attribute)
    if not pd.isna(row["order_id"]):
        attribute = {"name": "order_id", "value": "order_" + str(int(row["order_id"]))}
        attributes.append(attribute)
    if not pd.isna(row["workpiece_name"]):
        attribute = {"name": "workpiece_id", "value": row["workpiece_name"]}
        attributes.append(attribute)
    if not pd.isna(row["task_parameters.machine_id"]):
        attribute = {"name": "machine_id", "value": row["task_parameters.machine_id"]}
        attributes.append(attribute)
    if "task_parameters.waypoint" in row and not pd.isna(row["task_parameters.waypoint"]):
        attributes.append({"name": "waypoint", "value": row["task_parameters.waypoint"]})
    if "pose" in row and not pd.isna(row["pose"]):
        attributes.append({"name": "pose", "value": row["pose"]})
    if "state" in row and not pd.isna(row["state"]):
        attributes.append({"name": "state", "value": row["state"]})
    
    return attributes

def create_workpiece_event(
    index, row, events, relationships, relationship_dict, objects_dict, object_type_list
):
    """
    Create workpiece state or workpiece material events.

    :param index: Current event index.
    :param row: Dataframe row.
    :param events: List of events.
    :param relationships: List of relationships.
    :param object_type_list: List of object type names.
    :return: Events list and current event index.
    """
    workpiece_name = row["workpiece_name"]

    bool_base = 0
    bool_ring_1 = 0
    bool_ring_2 = 0
    bool_ring_3 = 0
    bool_cap = 0
    if not pd.isna(row["base_color"]):
        bool_base = 1
    len_ring_colors = len(ast.literal_eval(row["ring_colors"]))
    if len_ring_colors == 1:
        bool_ring_1 = 1
    elif len_ring_colors == 2:
        bool_ring_1 = 1
        bool_ring_2 = 1
    elif len_ring_colors == 3:
        bool_ring_1 = 1
        bool_ring_2 = 1
        bool_ring_3 = 1
    if not pd.isna(row["cap_color"]):
        bool_cap = 1

    if "workpiece_state" in object_type_list:
        workpiece_state_objects = relationship_dict[
            "workpiece_state_objects_" + str(workpiece_name)
        ]
        workpiece_state_object = None
        task_type = ""
        if bool_cap == 1:
            task_type = "Add Cap"
            matching_objects = [
                item
                for item in workpiece_state_objects
                if item["qualifier"]
                in [
                    "base_cap",
                    "base_ring_cap",
                    "base_ring_ring_cap",
                    "base_ring_ring_ring_cap",
                ]
            ]
            workpiece_state_object = matching_objects[0] if matching_objects else None
        elif bool_ring_3 == 1:
            task_type = "Add Ring 3"
            matching_objects = [
                item
                for item in workpiece_state_objects
                if item["qualifier"] == "base_ring_ring_ring"
            ]
            workpiece_state_object = matching_objects[0] if matching_objects else None
        elif bool_ring_2 == 1:
            task_type = "Add Ring 2"
            matching_objects = [
                item
                for item in workpiece_state_objects
                if item["qualifier"] == "base_ring_ring"
            ]
            workpiece_state_object = matching_objects[0] if matching_objects else None
        elif bool_ring_1 == 1:
            task_type = "Add Ring 1"
            matching_objects = [
                item
                for item in workpiece_state_objects
                if item["qualifier"] == "base_ring"
            ]
            workpiece_state_object = matching_objects[0] if matching_objects else None
        elif bool_base == 1:
            task_type = "Add Base"
            matching_objects = [
                item for item in workpiece_state_objects if item["qualifier"] == "base"
            ]
            workpiece_state_object = matching_objects[0] if matching_objects else None

        if workpiece_state_object:
            relationship = {
                "objectId": objects_dict[workpiece_state_object["objectId"]],
                "qualifier": workpiece_state_object["qualifier"],
            }
            relationships.append(relationship)

        if task_type:
            index += 1
            event_id = "e" + str(index + 1)
            event_dict = {
                "id": event_id,
                "type": task_type,
                "time": add_second_to_time_string(row["start_time"]),
                "ocel:timestamp": add_second_to_time_string(row["start_time"]),
                "attributes": create_event_attributes(row),
                "relationships": get_unique_dict_list(relationships),
            }
            events.append(event_dict)
    if "workpiece_material" in object_type_list:
        workpiece_material_objects = relationship_dict[
            "workpiece_material_objects_" + str(workpiece_name)
        ]
        workpiece_material_object = None
        task_type = ""
        if bool_cap == 1:
            task_type = "Add Material Cap"
            matching_objects = [
                item
                for item in workpiece_material_objects
                if item["qualifier"] == "material_cap"
            ]
            workpiece_material_object = (
                matching_objects[0] if matching_objects else None
            )
        elif bool_ring_3 == 1:
            task_type = "Add Material Ring"
            matching_objects = [
                item
                for item in workpiece_material_objects
                if item["qualifier"] == "material_ring"
            ]
            workpiece_material_object = (
                matching_objects[-1] if matching_objects else None
            )
        elif bool_ring_2 == 1:
            task_type = "Add Material Ring"
            matching_objects = [
                item
                for item in workpiece_material_objects
                if item["qualifier"] == "material_ring"
            ]
            workpiece_material_object = (
                matching_objects[-2] if len(matching_objects) == 2 else None
            )
        elif bool_ring_1 == 1:
            task_type = "Add Material Ring"
            matching_objects = [
                item
                for item in workpiece_material_objects
                if item["qualifier"] == "material_ring"
            ]
            workpiece_material_object = (
                matching_objects[-3] if len(matching_objects) == 3 else None
            )
        elif bool_base == 1:
            task_type = "Add Material Base"
            matching_objects = [
                item
                for item in workpiece_material_objects
                if item["qualifier"] == "material_base"
            ]
            workpiece_material_object = (
                matching_objects[0] if matching_objects else None
            )

        if workpiece_material_object:
            relationship = {
                "objectId": objects_dict[workpiece_material_object["objectId"]],
                "qualifier": workpiece_material_object["qualifier"],
            }
            relationships.append(relationship)

        if task_type:
            index += 1
            event_id = "e" + str(index + 1)
            event_dict = {
                "id": event_id,
                "type": task_type,
                "time": add_second_to_time_string(row["start_time"]),
                "attributes": create_event_attributes(row),
                "relationships": get_unique_dict_list(relationships),
            }
            events.append(event_dict)

    return events, index


def create_machine_relationships(
    row, relationships, object_id, objects_dict, object_id_dict
):
    """
    Create object relationships for events key in JSONOCEL 2.0.

    :param row: Pandas series of dataframe row.
    :param relationships: Object relationships list.
    :param object_type_list: List of object type names.
    :param object_id: Object ID index.
    :param relationship_dict: Dictionary of relationships for each object.
    :return: object relationships list and object ID index.
    """
    production_machine_object_id_dict = object_id_dict["production_machine"]
    non_production_machine_object_id_dict = object_id_dict["non_production_machine"]
    machine_name = row["task_parameters.machine_id"]

    if machine_name in production_machine_object_id_dict:
        object_id += 1
        relationship = {
            "objectId": objects_dict[
                "production_machine_"
                + str(
                    production_machine_object_id_dict[row["task_parameters.machine_id"]]
                )
            ],
            "qualifier": "production_machine",
        }
        relationships.append(relationship)
    elif machine_name in non_production_machine_object_id_dict:
        object_id += 1
        relationship = {
            "objectId": objects_dict[
                "non_production_machine_"
                + str(
                    non_production_machine_object_id_dict[
                        row["task_parameters.machine_id"]
                    ]
                )
            ],
            "qualifier": "non_production_machine",
        }
        relationships.append(relationship)

    return relationships, object_id


def create_workpiece_relationships(
    row, relationships, object_type_list, objects_dict, object_id, relationship_dict
):
    """
    Create object relationships for events key in JSONOCEL 2.0.

    :param row: Pandas series of dataframe row.
    :param relationships: Object relationships list.
    :param object_type_list: List of object type names.
    :param object_id: Object ID index.
    :param relationship_dict: Dictionary of relationships for each object.
    :return: object relationships list and object ID index.
    """
    workpiece_name = row["workpiece_name"]

    bool_base = 0
    bool_ring_1 = 0
    bool_ring_2 = 0
    bool_ring_3 = 0
    bool_cap = 0
    if not pd.isna(row["base_color"]):
        bool_base = 1
    len_ring_colors = len(ast.literal_eval(row["ring_colors"]))
    if len_ring_colors == 1:
        bool_ring_1 = 1
    elif len_ring_colors == 2:
        bool_ring_1 = 1
        bool_ring_2 = 1
    elif len_ring_colors == 3:
        bool_ring_1 = 1
        bool_ring_2 = 1
        bool_ring_3 = 1
    if not pd.isna(row["cap_color"]):
        bool_cap = 1

    if "workpiece_state" in object_type_list:
        workpiece_state_objects = relationship_dict[
            "workpiece_state_objects_" + str(workpiece_name)
        ]
        for workpiece_state_object in workpiece_state_objects:
            relationship = {
                "objectId": objects_dict[workpiece_state_object["objectId"]],
                "qualifier": workpiece_state_object["qualifier"],
            }
            if workpiece_state_object["qualifier"] == "base" and bool_base == 1:
                relationships.append(relationship)
            if workpiece_state_object["qualifier"] == "base_ring" and bool_ring_1 == 1:
                relationships.append(relationship)
            if (
                workpiece_state_object["qualifier"] == "base_ring_ring"
                and bool_ring_2 == 1
            ):
                relationships.append(relationship)
            if (
                workpiece_state_object["qualifier"] == "base_ring_ring_ring"
                and bool_ring_3 == 1
            ):
                relationships.append(relationship)
            if (
                workpiece_state_object["qualifier"]
                in [
                    "base_cap",
                    "base_ring_cap",
                    "base_ring_ring_cap",
                    "base_ring_ring_ring_cap",
                ]
                and bool_cap == 1
            ):
                relationships.append(relationship)
    if "workpiece_material" in object_type_list:
        workpiece_material_objects = relationship_dict[
            "workpiece_material_objects_" + str(workpiece_name)
        ]
        ring_order = sorted(
            [
                int(item["objectId"].split("_")[-1])
                for item in workpiece_material_objects
                if item["qualifier"] == "material_ring"
            ]
        )
        for workpiece_material_object in workpiece_material_objects:
            relationship = {
                "objectId": objects_dict[workpiece_material_object["objectId"]],
                "qualifier": workpiece_material_object["qualifier"],
            }
            if (
                workpiece_material_object["qualifier"] == "material_base"
                and bool_base == 1
            ):
                relationships.append(relationship)
            if workpiece_material_object["qualifier"] == "material_ring":
                order = int(workpiece_material_object["objectId"].split("_")[-1])
                index = ring_order.index(order)
                if index == 0 and bool_ring_1 == 1:
                    relationships.append(relationship)
                if index == 1 and bool_ring_2 == 1:
                    relationships.append(relationship)
                if index == 2 and bool_ring_3 == 1:
                    relationships.append(relationship)
            if (
                workpiece_material_object["qualifier"] == "material_cap"
                and bool_cap == 1
            ):
                relationships.append(relationship)

    return relationships, object_id


def create_event_relationships(
    row, object_type_list, object_id, objects_dict, relationship_dict, object_id_dict
):
    """
    Create object relationships for events key in JSONOCEL 2.0.

    :param row: Pandas series of dataframe row.
    :param object_type_list: List of object type names.
    :param object_id: Object ID index.
    :param objects_dict: Object ID to robot ID dictionary.
    :param relationship_dict: Dictionary of relationships for each object.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :return: object relationships list and object ID index.
    """
    relationships = []
    if not pd.isna(row["robot_id"]) and "robot" in object_type_list:
        object_id += 1
        robot_object_id_dict = object_id_dict["robot"]
        relationship = {
            "objectId": objects_dict[
                "robot_" + str(robot_object_id_dict[row["robot_id"]])
            ],
            "qualifier": "robot",
        }
        relationships.append(relationship)
    if not pd.isna(row["order_id"]) and "order" in object_type_list:
        order_object_id_dict = object_id_dict["order"]
        order_id_int = int(row["order_id"])
        if order_id_int in order_object_id_dict:
            object_id += 1
            relationship = {
                "objectId": objects_dict[
                    "order_" + str(order_object_id_dict[order_id_int])
                ],
                "qualifier": "order",
            }
            relationships.append(relationship)
    if not pd.isna(row["workpiece_name"]):
        workpiece_object_id_dict = object_id_dict["workpiece"]
        if (
            "workpiece" in object_type_list
            and row["workpiece_name"] in workpiece_object_id_dict
        ):
            object_id += 1
            relationship = {
                "objectId": objects_dict[
                    "workpiece_" + str(workpiece_object_id_dict[row["workpiece_name"]])
                ],
                "qualifier": "workpiece",
            }
            relationships.append(relationship)
        if (
            "workpiece_state" in object_type_list
            or "workpiece_material" in object_type_list
        ):
            relationships, object_id = create_workpiece_relationships(
                row,
                relationships,
                object_type_list,
                objects_dict,
                object_id,
                relationship_dict,
            )
    if not pd.isna(row["task_parameters.machine_id"]):
        machine_object_id_dict = object_id_dict["machine"]
        if (
            "machine" in object_type_list
            and row["task_parameters.machine_id"] in machine_object_id_dict
        ):
            object_id += 1
            relationship = {
                "objectId": objects_dict[
                    "machine_"
                    + str(machine_object_id_dict[row["task_parameters.machine_id"]])
                ],
                "qualifier": "machine",
            }
            relationships.append(relationship)
        if (
            "production_machine" in object_type_list
            or "non_production_machine" in object_type_list
        ):
            relationships, object_id = create_machine_relationships(
                row, relationships, object_id, objects_dict, object_id_dict
            )
    return relationships, object_id


def create_events(
    event_index,
    object_type_list,
    agent_task_history_df,
    game_start_time,
    objects_dict,
    relationship_dict,
    object_id_dict,
    robot_history_df,
):
    """
    Create events for events key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param agent_task_history_df: Agent task history dataframe.
    :param game_start_time: Game start time string.
    :param objects_dict: Object ID to robot ID dictionary.
    :param relationship_dict: Dictionary of relationships for each object.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :param robot_history_df: ""
    :return: Events list.
    """
    
    if agent_task_history_df.empty:
        return [], event_index

    if not robot_history_df.empty and "game_id" in robot_history_df.columns:
        try:
            agent_task_history_df = agent_task_history_df.merge(
                robot_history_df[["game_id", "number", "game_time", "pose", "state"]],
                left_on=["game_id", "robot_id", "start_time"],
                right_on=["game_id", "number", "game_time"],
                how="left"
            )
        except (KeyError, ValueError) as e:
            print(f"Warning: Could not merge robot_history: {e}")
    
    if "start_time" in agent_task_history_df.columns:
        start_time = datetime.strptime(game_start_time, "%Y_%m_%d_%H_%M_%S")
        agent_task_history_df["start_time"] = agent_task_history_df["start_time"].apply(
            lambda x: start_time + timedelta(seconds=x)
        )
        agent_task_history_df["start_time"] = agent_task_history_df["start_time"].apply(
            lambda x: x.strftime("%Y-%m-%dT%H:%M:%SZ")
        )
    
    sort_columns = []
    if "workpiece_name" in agent_task_history_df.columns:
        sort_columns.append("workpiece_name")
    if "start_time" in agent_task_history_df.columns:
        sort_columns.append("start_time")
    if "robot_id" in agent_task_history_df.columns:
        sort_columns.append("robot_id")
    
    if sort_columns:
        agent_task_history_df = agent_task_history_df.sort_values(by=sort_columns)
    agent_task_history_df.reset_index(drop=True, inplace=True)
    
    columns_to_check = ["base_color", "ring_colors", "cap_color"]

    available_columns = [col for col in columns_to_check if col in agent_task_history_df.columns]
    
    if available_columns:
        shifted_df = agent_task_history_df[available_columns].shift()

        def compare_with_nan_handling(df1, df2):
            return (df1 == df2) | (df1.isna() & df2.isna())

        agent_task_history_df["workpiece_change_detected"] = ~compare_with_nan_handling(
            agent_task_history_df[available_columns], shifted_df
        ).all(axis=1)
    else:
        agent_task_history_df["workpiece_change_detected"] = False

    event_sort_columns = []
    if "start_time" in agent_task_history_df.columns:
        event_sort_columns.append("start_time")
    if "robot_id" in agent_task_history_df.columns:
        event_sort_columns.append("robot_id")
    
    if event_sort_columns:
        agent_task_history_df = agent_task_history_df.sort_values(by=event_sort_columns)
    agent_task_history_df.reset_index(drop=True, inplace=True)

    events = []
    object_id = 0

    for _, row in agent_task_history_df.iterrows():
        event_index += 1
        event_id = "e" + str(event_index)
        relationships, object_id = create_event_relationships(
            row,
            object_type_list,
            object_id,
            objects_dict,
            relationship_dict,
            object_id_dict,
        )
        event_dict = {
            "id": event_id,
            "type": row["task_type"],
            "time": row["start_time"],
            "ocel:timestamp": row["start_time"],
            "attributes": create_event_attributes(row),
            "relationships": relationships,
        }
        events.append(event_dict)
        if (
            "workpiece_state" in object_type_list
            or "workpiece_material" in object_type_list
        ):
            if row["workpiece_change_detected"] and not pd.isna(row["workpiece_name"]):
                events, event_index = create_workpiece_event(
                    event_index,
                    row,
                    events,
                    relationships,
                    relationship_dict,
                    objects_dict,
                    object_type_list,
                )

    return events, event_index


def update_object_ids(json_data, objects_dict):
    """
    Update objectIds in object relationships.

    :param json_data: JSONOCEL data.
    :param objects_dict: Object ID to robot ID dictionary.
    :return:
    """
    for obj in json_data.get("objects", []):
        if isinstance(obj, dict):  # Ensure obj is a dictionary
            relationships = obj.get("relationships", [])
            if isinstance(relationships, list):  # Ensure relationships is a list
                for relationship in relationships:
                    if isinstance(
                        relationship, dict
                    ):  # Ensure relationship is a dictionary
                        old_object_id = relationship.get("objectId")
                        if old_object_id in objects_dict:
                            relationship["objectId"] = objects_dict[old_object_id]
    return json_data


def create_ocel(
    object_type_list,
    game_start_time,
    agent_task_history_df,
    machines_df,
    workpiece_history_df,
    orders_df,
    shelf_slot_history_df,
    robot_history_df,
):
    """
    Create dictionary in JSONOCEL 2.0 standard.

    :param object_type_list: List of object type names.
    :param game_start_time: Game start time string.
    :param agent_task_history_df: Agent task history dataframe.
    :param machines_df: Machine dataframe.
    :param workpiece_history_df: Workpiece history dataframe.
    :param orders_df: Orders dataframe.
    :param shelf_slot_history_df: Dataframe that contains all machine storage history.
    :param robot_history_df: Robot history dataframe.
    :return:
    """
    ocel = {}

    event_types = init_event_types(object_type_list)
    object_types = combine_object_types(object_type_list)
    
    game_index_list = set()
    if not agent_task_history_df.empty and "game_id" in agent_task_history_df.columns:
        game_index_list.update(agent_task_history_df["game_id"].dropna().unique().tolist())
    if not machines_df.empty and "game_id" in machines_df.columns:
        game_index_list.update(machines_df["game_id"].dropna().unique().tolist())
    if not orders_df.empty and "game_id" in orders_df.columns:
        game_index_list.update(orders_df["game_id"].dropna().unique().tolist())
    if not robot_history_df.empty and "game_id" in robot_history_df.columns:
        game_index_list.update(robot_history_df["game_id"].dropna().unique().tolist())
    if not workpiece_history_df.empty and "game_id" in workpiece_history_df.columns:
        game_index_list.update(workpiece_history_df["game_id"].dropna().unique().tolist())
    
    game_index_list = sorted(list(game_index_list))
    
    if not game_index_list:
        raise ValueError("No game_ids found in any dataframe. Cannot create OCEL.")
    
    print(game_index_list)
    events = []
    objects = []
    objects_dict = {}
    event_index = 0
    game_index_dict = {
        "order_index": 0,
        "robot_index": 0,
        "machine_index": 0,
        "production_machine_index": 0,
        "non_production_machine_index": 0,
        "workpiece_index": 0,
        "base_index": 0,
        "base_cap_index": 0,
        "base_ring_index": 0,
        "base_ring_cap_index": 0,
        "base_ring_ring_index": 0,
        "base_ring_ring_cap_index": 0,
        "base_ring_ring_ring_index": 0,
        "base_ring_ring_ring_cap_index": 0,
        "material_base_index": 0,
        "material_ring_index": 0,
        "material_cap_index": 0,
    }
    for game_index in game_index_list:
        if not agent_task_history_df.empty and "game_id" in agent_task_history_df.columns:
            agent_task_history_df_game = agent_task_history_df[
                agent_task_history_df["game_id"] == game_index
            ]
        else:
            agent_task_history_df_game = pd.DataFrame()
            
        if not machines_df.empty and "game_id" in machines_df.columns:
            machines_df_game = machines_df[machines_df["game_id"] == game_index]
        else:
            machines_df_game = pd.DataFrame()
            
        if not workpiece_history_df.empty and "game_id" in workpiece_history_df.columns:
            workpiece_history_df_game = workpiece_history_df[
                workpiece_history_df["game_id"] == game_index
            ]
        else:
            workpiece_history_df_game = pd.DataFrame()
            
        if not orders_df.empty and "game_id" in orders_df.columns:
            orders_df_game = orders_df[orders_df["game_id"] == game_index]
        else:
            orders_df_game = pd.DataFrame()
            
        if not shelf_slot_history_df.empty and "game_id" in shelf_slot_history_df.columns:
            shelf_slot_history_df_game = shelf_slot_history_df[
                shelf_slot_history_df["game_id"] == game_index
            ]
        else:
            shelf_slot_history_df_game = pd.DataFrame()
            
        if not robot_history_df.empty and "game_id" in robot_history_df.columns:
            robot_history_df_game = robot_history_df[
                robot_history_df["game_id"] == game_index
            ]
        else:
            robot_history_df_game = pd.DataFrame()
        game_objects, game_objects_dict, relationship_dict, object_id_dict = (
            create_objects(
                object_type_list,
                agent_task_history_df_game,
                machines_df_game,
                workpiece_history_df_game,
                orders_df_game,
                shelf_slot_history_df_game,
                game_index,
                game_index_dict,
                robot_history_df_game,
            )
        )
        game_events, event_index = create_events(
            event_index,
            object_type_list,
            agent_task_history_df_game,
            game_start_time,
            game_objects_dict,
            relationship_dict,
            object_id_dict,
            robot_history_df_game,
        )
        events.extend(game_events)
        objects.extend(game_objects)
        objects_dict.update(game_objects_dict)

    ocel["eventTypes"] = event_types
    ocel["objectTypes"] = object_types
    ocel["events"] = events
    ocel["objects"] = objects

    ocel = update_object_ids(ocel, objects_dict)

    return ocel


def create_ocels(object_type_list, config_id=""):
    """
    Create OCELs from transformed data dataframes.

    :param object_type_list: List of object type names.
    :param config_id:
    :return: None. OCELs saved as JSONOCEL in OCEL Directory.
    """
    transformed_files = os.listdir(TRANSFORMED_DIRECTORY)
    agent_task_history_list = [
        s for s in transformed_files if s.startswith("agent_task_history")
    ]
    agent_task_history_list = [s for s in agent_task_history_list if len(s) > 18]

    start_time_list = []
    for agent_task_history_file in agent_task_history_list:
        start_time = agent_task_history_file.replace(".csv", "").split("_")
        start_time = "_".join(start_time[3:])
        start_time_list.append(start_time)

    datetime_objects = [
        datetime.strptime(date_string, "%Y_%m_%d_%H_%M_%S")
        for date_string in start_time_list
    ]
    latest_date = max(datetime_objects)
    latest_date_string = latest_date.strftime("%Y_%m_%d_%H_%M_%S")

    agent_task_history_file_name = "agent_task_history_" + latest_date_string + ".csv"
    agent_task_history_path = os.path.join(
        TRANSFORMED_DIRECTORY, agent_task_history_file_name
    )
    agent_task_history_df = pd.read_csv(agent_task_history_path, sep="|")
    agent_task_history_df.to_csv(agent_task_history_path)
    print(agent_task_history_df.head())
    machines_file_name = "machines_" + latest_date_string + ".csv"
    machines_path = os.path.join(TRANSFORMED_DIRECTORY, machines_file_name)
    machines_df = pd.read_csv(machines_path, sep="|")
    workpiece_history_file_name = "workpiece_history_" + latest_date_string + ".csv"
    workpiece_history_path = os.path.join(
        TRANSFORMED_DIRECTORY, workpiece_history_file_name
    )
    workpiece_history_df = pd.read_csv(workpiece_history_path, sep="|")
    orders_file_name = "orders_" + latest_date_string + ".csv"
    orders_path = os.path.join(TRANSFORMED_DIRECTORY, orders_file_name)
    orders_df = pd.read_csv(orders_path, sep="|")
    shelf_slot_history_file_name = "shelf_slot_history_" + latest_date_string + ".csv"
    shelf_slot_history_path = os.path.join(
        TRANSFORMED_DIRECTORY, shelf_slot_history_file_name
    )
    shelf_slot_history_df = pd.read_csv(shelf_slot_history_path, sep="|")
    robot_history_file_name = "robot_history_" + latest_date_string + ".csv"
    robot_history_path = os.path.join(TRANSFORMED_DIRECTORY, robot_history_file_name)
    robot_history_df = pd.read_csv(robot_history_path, sep="|")

    ocel = create_ocel(
        object_type_list,
        latest_date_string,
        agent_task_history_df,
        machines_df,
        workpiece_history_df,
        orders_df,
        shelf_slot_history_df,
        robot_history_df,
    )

    validate_jsonocel(ocel)

    json_path = os.path.join(
        OBJECT_CENTRIC_EVENT_LOG_DIRECTORY,
        config_id + "event_log_" + latest_date_string + ".json",
    )
    jsonocel_path = os.path.join(
        OBJECT_CENTRIC_EVENT_LOG_DIRECTORY,
        config_id + "event_log_" + latest_date_string + ".jsonocel",
    )
    sqlite_path = os.path.join(
        OBJECT_CENTRIC_EVENT_LOG_DIRECTORY,
        config_id + "event_log_" + latest_date_string + ".sqlite",
    )
    xml_path = os.path.join(
        OBJECT_CENTRIC_EVENT_LOG_DIRECTORY,
        config_id + "event_log_" + latest_date_string + ".xmlocel",
    )
    with open(json_path, "w") as f:
        json.dump(ocel, f, indent=4)
    with open(jsonocel_path, "w") as f:
        json.dump(ocel, f, indent=4)

    jsonocel = pm4py.read_ocel2_json(json_path)
    log = pm4py.write_ocel2_sqlite(jsonocel, sqlite_path)
    log = pm4py.write_ocel2_xml(jsonocel, xml_path)



def create_single_ocels(object_type_list, config_id=""):
    """
    Create OCELs from transformed data dataframes.

    :param object_type_list: List of object type names.
    :param config_id:

    :return: None. OCELs saved as JSONOCEL in OCEL Directory.
    """
    transformed_files = os.listdir(TRANSFORMED_DIRECTORY)
    agent_task_history_list = [
        s for s in transformed_files if s.startswith("agent_task_history")
    ]
    agent_task_history_list = [s for s in agent_task_history_list if len(s) > 18]

    if not agent_task_history_list:
        other_files = [s for s in transformed_files if any(s.startswith(prefix) for prefix in 
                      ["machines_", "orders_", "robot_history_", "workpiece_history_"])]
        if not other_files:
            raise ValueError("No transformed data files found in TRANSFORMED_DIRECTORY")
        
        sample_file = other_files[0]
        if sample_file.startswith("machines_"):
            start_time = sample_file.replace(".csv", "").replace("machines_", "")
        elif sample_file.startswith("orders_"):
            start_time = sample_file.replace(".csv", "").replace("orders_", "")
        elif sample_file.startswith("robot_history_"):
            start_time = sample_file.replace(".csv", "").replace("robot_history_", "")
        elif sample_file.startswith("workpiece_history_"):
            start_time = sample_file.replace(".csv", "").replace("workpiece_history_", "")
        else:
            raise ValueError(f"Could not extract timestamp from file: {sample_file}")
        
        start_time_list = [start_time]
    else:
        start_time_list = []
        for agent_task_history_file in agent_task_history_list:
            start_time = agent_task_history_file.replace(".csv", "").split("_")
            start_time = "_".join(start_time[3:])
            start_time_list.append(start_time)

    datetime_objects = [
        datetime.strptime(date_string, "%Y_%m_%d_%H_%M_%S")
        for date_string in start_time_list
    ]
    latest_date = max(datetime_objects)
    latest_date_string = latest_date.strftime("%Y_%m_%d_%H_%M_%S")
    
    agent_task_history_file_name = "agent_task_history_" + latest_date_string + ".csv"
    agent_task_history_path = os.path.join(
        TRANSFORMED_DIRECTORY, agent_task_history_file_name
    )
    
    if os.path.exists(agent_task_history_path):
        agent_task_history_df = pd.read_csv(agent_task_history_path, sep="|")
    else:
        print(f"Warning: agent_task_history file not found: {agent_task_history_file_name}")
        print("Creating empty agent_task_history DataFrame.")
        agent_task_history_df = pd.DataFrame()

    machines_file_name = "machines_" + latest_date_string + ".csv"
    machines_path = os.path.join(TRANSFORMED_DIRECTORY, machines_file_name)
    machines_df = pd.read_csv(machines_path, sep="|")

    workpiece_history_file_name = "workpiece_history_" + latest_date_string + ".csv"
    workpiece_history_path = os.path.join(
        TRANSFORMED_DIRECTORY, workpiece_history_file_name
    )
    workpiece_history_df = pd.read_csv(workpiece_history_path, sep="|")

    orders_file_name = "orders_" + latest_date_string + ".csv"
    orders_path = os.path.join(TRANSFORMED_DIRECTORY, orders_file_name)
    orders_df = pd.read_csv(orders_path, sep="|")

    shelf_slot_history_file_name = "shelf_slot_history_" + latest_date_string + ".csv"
    shelf_slot_history_path = os.path.join(
        TRANSFORMED_DIRECTORY, shelf_slot_history_file_name
    )
    shelf_slot_history_df = pd.read_csv(shelf_slot_history_path, sep="|")

    robot_history_file_name = "robot_history_" + latest_date_string + ".csv"
    robot_history_path = os.path.join(TRANSFORMED_DIRECTORY, robot_history_file_name)
    robot_history_df = pd.read_csv(robot_history_path, sep="|")

    os.makedirs(OBJECT_CENTRIC_EVENT_LOG_DIRECTORY, exist_ok=True)
    
    game_ids = set()
    if not agent_task_history_df.empty and "game_id" in agent_task_history_df.columns:
        game_ids.update(agent_task_history_df["game_id"].dropna().astype(str).unique())
    if "game_id" in machines_df.columns:
        game_ids.update(machines_df["game_id"].dropna().astype(str).unique())
    if "game_id" in orders_df.columns:
        game_ids.update(orders_df["game_id"].dropna().astype(str).unique())
    if "game_id" in robot_history_df.columns:
        game_ids.update(robot_history_df["game_id"].dropna().astype(str).unique())
    if "game_id" in workpiece_history_df.columns:
        game_ids.update(workpiece_history_df["game_id"].dropna().astype(str).unique())
    
    if not game_ids:
        raise ValueError("No game_ids found in transformed data. Cannot create OCEL files.")
    
    print(f"Found {len(game_ids)} unique game_id(s): {sorted(game_ids)}")
    
    for gid in sorted(game_ids):
        if not agent_task_history_df.empty and "game_id" in agent_task_history_df.columns:
            a = agent_task_history_df[agent_task_history_df["game_id"].astype(str) == gid]
        else:
            a = pd.DataFrame()
        
        m = machines_df[machines_df["game_id"].astype(str) == gid] if "game_id" in machines_df.columns else pd.DataFrame()
        w = workpiece_history_df[workpiece_history_df["game_id"].astype(str) == gid] if "game_id" in workpiece_history_df.columns else pd.DataFrame()
        o = orders_df[orders_df["game_id"].astype(str) == gid] if "game_id" in orders_df.columns else pd.DataFrame()
        s = shelf_slot_history_df[shelf_slot_history_df["game_id"].astype(str) == gid] if "game_id" in shelf_slot_history_df.columns else pd.DataFrame()
        r = robot_history_df[robot_history_df["game_id"].astype(str) == gid] if "game_id" in robot_history_df.columns else pd.DataFrame()

        if a.empty:
            print(f"Skipping game_id {gid}: agent_task_history empty (keine Events).")
            continue

        print(f"Creating OCEL for game_id: {gid}")
        ocel = create_ocel(object_type_list, latest_date_string, a, m, w, o, s, r)

        print(f"▶ OCEL JSON für game_id {gid}:\n{json.dumps(ocel, indent=2)}")
        
        base = os.path.join(
            OBJECT_CENTRIC_EVENT_LOG_DIRECTORY,
            f"{config_id}_event_log_game_{gid}",
        )

        with open(base + ".jsonocel", "w") as f:
            json.dump(ocel, f, indent=4)
     
    
def generate_ocel_for_all_games(config_id="config_6", object_type_list=None):
    """
    Generate OCEL files for all games in MongoDB.
    
    :param config_id: Configuration ID for naming output files.
    :param object_type_list: List of object types. If None, uses OCEL_CONFIG_6.
    :return: Dictionary with status and information about generated files.
    """
    if object_type_list is None:
        object_type_list = OCEL_CONFIG_6
    
    try:
        create_single_ocels(object_type_list, config_id)
        return {
            "status": "success",
            "message": "OCEL files generated successfully for all games"
        }
    except Exception as e:
        import traceback
        error_msg = f"Error generating OCEL: {str(e)}"
        print(f" {error_msg}")
        print("Full traceback:")
        traceback.print_exc()
        return {
            "status": "error",
            "message": error_msg
        }


def generate_ocel_for_game(game_id, config_id="config_6", object_type_list=None):
    """
    Generate OCEL file for a specific game.
    
    :param game_id: MongoDB game ID (as string).
    :param config_id: Configuration ID for naming output files.
    :param object_type_list: List of object types. If None, uses OCEL_CONFIG_6.
    :return: Dictionary with status and information about generated file.
    """
    if object_type_list is None:
        object_type_list = OCEL_CONFIG_6
    
    try:
        create_single_ocels(object_type_list, config_id)
        
        return {
            "status": "success",
            "message": f"OCEL file generated successfully for game {game_id}",
            "game_id": game_id
        }
    except Exception as e:
        error_msg = f"Error generating OCEL for game {game_id}: {str(e)}"
        print(f" {error_msg}")
        return {
            "status": "error",
            "message": error_msg,
            "game_id": game_id
        }



if __name__ == "__main__":
    generate_ocel_for_all_games()

   
