"""
objects.py.

This script contains functions to create objects for all object types.
"""

import ast
import re

import pandas as pd

from ocel.utils import create_shelf_slot_attributes


def get_object_id(item):
    """
    Get object ID from object list item.

    :param item: Object list item.
    :return: object ID.
    """
    object_type = item["type"]
    object_id = ""

    workpiece_state_list = [
        "base",
        "base_cap",
        "base_ring",
        "base_ring_cap",
        "base_ring_ring",
        "base_ring_ring_cap",
        "base_ring_ring_ring",
        "base_ring_ring_ring_cap",
    ]

    if object_type == "robot":
        value = [
            attribute["value"]
            for attribute in item["attributes"]
            if attribute["name"] == "robot_id"
        ]
        object_id = value[0] if value else ""
    if object_type == "machine":
        value = [
            attribute["value"]
            for attribute in item["attributes"]
            if attribute["name"] == "machine_id"
        ]
        object_id = value[0] if value else ""
    if object_type == "production_machine":
        value = [
            attribute["value"]
            for attribute in item["attributes"]
            if attribute["name"] == "machine_id"
        ]
        object_id = value[0] if value else ""
    if object_type == "non_production_machine":
        value = [
            attribute["value"]
            for attribute in item["attributes"]
            if attribute["name"] == "machine_id"
        ]
        object_id = value[0] if value else ""
    if object_type == "workpiece":
        value = [
            attribute["value"]
            for attribute in item["attributes"]
            if attribute["name"] == "workpiece_id"
        ]
        object_id = value[0] if value else ""
    if object_type in workpiece_state_list:
        value = [
            attribute["value"]
            for attribute in item["attributes"]
            if attribute["name"] == "workpiece_state_id"
        ]
        object_id = value[0] if value else ""
    if object_type == "material_base":
        value = [
            attribute["value"]
            for attribute in item["attributes"]
            if attribute["name"] == "material_base_id"
        ]
        object_id = value[0] if value else ""
    if object_type == "material_ring":
        value = [
            attribute["value"]
            for attribute in item["attributes"]
            if attribute["name"] == "material_ring_id"
        ]
        object_id = value[0] if value else ""
    if object_type == "material_cap":
        value = [
            attribute["value"]
            for attribute in item["attributes"]
            if attribute["name"] == "material_cap_id"
        ]
        object_id = value[0] if value else ""
    if object_type == "order":
        value = [
            attribute["value"]
            for attribute in item["attributes"]
            if attribute["name"] == "order_id"
        ]
        object_id = value[0] if value else ""

    return object_id


def create_object_relationships(
    object_type_list,
    dataframe,
    column,
    object_type,
    object_id,
    game_index,
    object_id_dict=None,
    relationship_dict=None,
):
    """
    Create object relationships for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains IDs and object relationships.
    :param column: Object ID column name.
    :param object_type: Object type.
    :param object_id: Object ID value.
    :param game_index: Last value of game object index.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :param relationship_dict: Dictionary of relationships for each object.
    :return: Object relationship list.
    """
    if relationship_dict is None:
        relationship_dict = {}
    if object_id_dict is None:
        object_id_dict = {}
    if column not in dataframe.columns:
        return []
    relationships = []
    dataframe = dataframe[dataframe[column] == object_id]
    object_type_list_copy = object_type_list.copy()

    if object_type in object_type_list:
        object_type_list_copy.remove(object_type)

    relationship = {
        "objectId": "game_" + str(game_index),
        "qualifier": "game",
    }
    relationships.append(relationship)

    if relationship_dict:
        workpiece_list = sorted(dataframe["workpiece_name"].dropna().unique().tolist())
        for workpiece in workpiece_list:
            workpiece_df = dataframe[dataframe["workpiece_name"] == workpiece]
            workpiece_df = workpiece_df[
                ["workpiece_name", "base_color", "ring_colors", "cap_color"]
            ]
            workpiece_df = workpiece_df.drop_duplicates()
            if "workpiece_state" in object_type_list:
                obj_dict, _, _ = create_workpiece_state_object(
                    workpiece_df, index_dict=None
                )
                workpiece_state_list = list(obj_dict.keys())
                workpiece_state_list = [
                    re.sub(r"_\d+$", "", workpiece_state)
                    for workpiece_state in workpiece_state_list
                ]
                if obj_dict:
                    workpiece_relationships = relationship_dict[
                        "workpiece_state_objects_" + str(workpiece)
                    ]
                    workpiece_relationships = [
                        item
                        for item in workpiece_relationships
                        if re.sub(r"_\d+$", "", item["objectId"])
                        in workpiece_state_list
                    ]
                    if workpiece_relationships:
                        relationships.extend(workpiece_relationships)
            if "workpiece_material" in object_type_list:
                obj_dict, _, _ = create_workpiece_material_object(
                    workpiece_df, index_dict=None
                )
                workpiece_material_list = list(set(obj_dict.keys()))
                workpiece_material_list = [
                    re.sub(r"_\d+$", "", workpiece_material)
                    for workpiece_material in workpiece_material_list
                ]
                if obj_dict:
                    workpiece_relationships = relationship_dict[
                        "workpiece_material_objects_" + str(workpiece)
                    ]
                    workpiece_relationships = [
                        item
                        for item in workpiece_relationships
                        if re.sub(r"_\d+$", "", item["objectId"])
                        in workpiece_material_list
                    ]
                    if workpiece_relationships:
                        relationships.extend(workpiece_relationships)

    if "robot" in object_type_list_copy:
        object_list = sorted(dataframe["robot_id"].dropna().unique().tolist())
        if object_list and "robot" in object_id_dict:
            robot_object_id_dict = object_id_dict["robot"]
            for robot_id in object_list:
                relationship = {
                    "objectId": "robot_" + str(robot_object_id_dict[robot_id]),
                    "qualifier": "robot",
                }
                relationships.append(relationship)
    if "machine" in object_type_list_copy:
        object_list = sorted(
            dataframe["task_parameters.machine_id"].dropna().unique().tolist()
        )
        if object_list and "machine" in object_id_dict:
            machine_object_id_dict = object_id_dict["machine"]
            for machine_id in object_list:
                relationship = {
                    "objectId": "machine_" + str(machine_object_id_dict[machine_id]),
                    "qualifier": "machine",
                }
                relationships.append(relationship)
    if "production_machine" in object_type_list_copy:
        object_list = sorted(
            dataframe[
                dataframe["task_parameters.machine_id"].isin(
                    ["C-CS1", "C-CS2", "C-RS1", "C-RS2"]
                )
            ]["task_parameters.machine_id"]
            .unique()
            .tolist()
        )
        if object_list and "production_machine" in object_id_dict:
            production_machine_object_id_dict = object_id_dict["production_machine"]
            for production_machine_id in object_list:
                relationship = {
                    "objectId": "production_machine_"
                    + str(production_machine_object_id_dict[production_machine_id]),
                    "qualifier": "production_machine",
                }
                relationships.append(relationship)
    if "non_production_machine" in object_type_list_copy:
        object_list = sorted(
            dataframe[
                dataframe["task_parameters.machine_id"].isin(["C-BS", "C-DS", "C-SS"])
            ]["task_parameters.machine_id"]
            .unique()
            .tolist()
        )
        if object_list and "non_production_machine" in object_id_dict:
            non_production_machine_object_id_dict = object_id_dict[
                "non_production_machine"
            ]
            for non_production_machine_id in object_list:
                relationship = {
                    "objectId": "non_production_machine_"
                    + str(
                        non_production_machine_object_id_dict[non_production_machine_id]
                    ),
                    "qualifier": "non_production_machine",
                }
                relationships.append(relationship)
    if "workpiece" in object_type_list_copy:
        dataframe = dataframe[dataframe[column] == object_id]
        dataframe = dataframe.dropna(subset=["base_color"])
        object_list = sorted(dataframe["workpiece_name"].dropna().unique().tolist())
        if object_list and "workpiece" in object_id_dict:
            workpiece_object_id_dict = object_id_dict["workpiece"]
            for workpiece_id in object_list:
                relationship = {
                    "objectId": "workpiece_"
                    + str(workpiece_object_id_dict[workpiece_id]),
                    "qualifier": "workpiece",
                }
                relationships.append(relationship)
    if "order" in object_type_list_copy:
        dataframe = dataframe[dataframe[column] == object_id]
        object_list = sorted(dataframe["order_id"].dropna().unique().tolist())
        if object_list and "order" in object_id_dict:
            order_object_id_dict = object_id_dict["order"]
            for order_id in object_list:
                # Skip order_id if it's not in the dictionary (e.g., 0.0 for tasks without orders)
                if order_id not in order_object_id_dict:
                    continue
                relationship = {
                    "objectId": "order_" + str(int(order_object_id_dict[order_id])),
                    "qualifier": "order",
                }
                relationships.append(relationship)

    return relationships


def create_game_relationships(object_list):
    """
    Create game-object relationships for objects key in JSONOCEL 2.0.

    :param object_list: List of all objects of a game.
    :return: Object relationship list.
    """
    relationships = []

    if object_list:
        for item in object_list:
            object_id = get_object_id(item)
            relationship = {
                "objectId": str(object_id),
                "qualifier": str(item["type"]),
            }
            relationships.append(relationship)

    return relationships


def create_game_object(object_list, game_index):
    """
    Create game object for objects key in JSONOCEL 2.0.

    :param object_list: List of all objects of a game.
    :param game_index: Last value of game object index.
    :return: Object ID to game ID dictionary, game objects list and object ID index.
    """
    object_dict = {}
    objects = []
    object_id = "g" + str(game_index)
    game_object = {
        "id": object_id,
        "type": "game",
        "attributes": [
            {
                "name": "game_id",
                "value": "game_" + str(game_index),
            }
        ],
        "relationships": create_game_relationships(object_list),
    }

    object_dict["game_" + str(game_index)] = object_id
    objects.append(game_object)

    return object_dict, objects


def update_object_id_dict(object_id_dict, object_type, object_index, object_list):
    """
    Update object ID dictionary with the objects of the current game.

    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :param object_type: Object type.
    :param object_index: Current object index.
    :param object_list: List of all objects of a game.
    :return:
    """
    object_id_dict_value = {
        obj: object_index + 1 + i for i, obj in enumerate(object_list)
    }
    object_id_dict[object_type] = object_id_dict_value

    return object_id_dict


def create_robot_object(
    object_type_list,
    dataframe,
    game_index,
    game_index_dict,
    object_id_dict,
    relationship_dict,
):
    """
    Create robot objects for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains all robot IDs and object relationships.
    :param game_index: Last value of game object index.
    :param game_index_dict: Dictionary of the current index for each object, in order to keep them unique between games.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :param relationship_dict: Dictionary of relationships for each object.
    :return: Object ID to robot ID dictionary, robot objects list.
    """
    if dataframe.empty or "robot_id" not in dataframe.columns:
        return {}, [], game_index_dict, object_id_dict

    robot_list = sorted(dataframe["robot_id"].unique())
    object_index = game_index_dict["robot_index"]
    object_dict = {}
    objects = []
    robot_object_id_dict = object_id_dict["robot"]
    for robot_id in robot_list:
        object_index += 1
        game_index_dict["robot_index"] = object_index
        object_id = "r" + str(object_index)
        robot_object = {
            "id": object_id,
            "type": "robot",
            "attributes": [
                {
                    "name": "robot_id",
                    "value": "robot_" + str(robot_object_id_dict[robot_id]),
                }
            ],
            "relationships": create_object_relationships(
                object_type_list,
                dataframe,
                "robot_id",
                "robot",
                robot_id,
                game_index,
                object_id_dict,
                relationship_dict,
            ),
        }

        object_dict["robot_" + str(robot_object_id_dict[robot_id])] = object_id
        objects.append(robot_object)

    return object_dict, objects, game_index_dict, object_id_dict


def create_machine_object(
    object_type_list,
    dataframe,
    agent_task_history_df,
    shelf_slot_history_df,
    game_index,
    game_index_dict,
    object_id_dict,
    relationship_dict,
):
    """
    Create machine objects for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains all machine IDs.
    :param agent_task_history_df: Dataframe that contains all object relationships.
    :param shelf_slot_history_df: Dataframe that contains all machine storage history.
    :param game_index: Last value of game object index.
    :param game_index_dict: Dictionary of the current index for each object, in order to keep them unique between games.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :param relationship_dict: Dictionary of relationships for each object.
    :return: object ID to robot ID dictionary, robot objects list.
    """
    machine_list = sorted(dataframe["name"].unique())

    object_index = game_index_dict["machine_index"]
    object_dict = {}
    objects = []
    machine_object_id_dict = object_id_dict["machine"]
    for machine_id in machine_list:
        object_index += 1
        game_index_dict["machine_index"] = object_index
        object_id = "m" + str(object_index)

        machine_attributes = [
            {
                "name": "machine_id",
                "value": "machine_" + str(machine_object_id_dict[machine_id]),
            },
            {
                "name": "type",
                "value": dataframe.loc[dataframe["name"] == machine_id, "mtype"].values[
                    0
                ],
            },
            {
                "name": "available_colors",
                "value": str(
                    dataframe.loc[
                        dataframe["name"] == machine_id, "available_colors"
                    ].values[0]
                ),
            },
        ]
        shelf_slot_attributes = create_shelf_slot_attributes(
            shelf_slot_history_df, machine_id
        )
        if shelf_slot_attributes:
            machine_attributes.extend(shelf_slot_attributes)
        machine_object = {
            "id": object_id,
            "type": "machine",
            "attributes": machine_attributes,
            "relationships": create_object_relationships(
                object_type_list,
                agent_task_history_df,
                "task_parameters.machine_id",
                "machine",
                machine_id,
                game_index,
                object_id_dict,
                relationship_dict,
            ),
        }

        object_dict["machine_" + str(machine_object_id_dict[machine_id])] = object_id
        objects.append(machine_object)

    return object_dict, objects, game_index_dict, object_id_dict


def create_production_machine_object(
    object_type_list,
    dataframe,
    agent_task_history_df,
    game_index,
    game_index_dict,
    object_id_dict,
    relationship_dict,
):
    """
    Create production machine objects for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains all machine IDs.
    :param agent_task_history_df: Dataframe that contains all object relationships.
    :param game_index: Last value of game object index.
    :param game_index_dict: Dictionary of the current index for each object, in order to keep them unique between games.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :param relationship_dict: Dictionary of relationships for each object.
    :return: object ID to robot ID dictionary, robot objects list.
    """
    dataframe = dataframe[dataframe["mtype"].isin(["CS", "RS"])]
    production_machine_list = sorted(dataframe["name"].unique())

    object_index = game_index_dict["production_machine_index"]
    object_dict = {}
    objects = []
    production_machine_object_id_dict = object_id_dict["production_machine"]
    for production_machine_id in production_machine_list:
        object_index += 1
        game_index_dict["production_machine_index"] = object_index
        object_id = "pm" + str(object_index)

        production_machine_attributes = [
            {
                "name": "machine_id",
                "value": "production_machine_"
                + str(production_machine_object_id_dict[production_machine_id]),
            },
            {
                "name": "type",
                "value": dataframe.loc[
                    dataframe["name"] == production_machine_id, "mtype"
                ].values[0],
            },
            {
                "name": "available_colors",
                "value": str(
                    dataframe.loc[
                        dataframe["name"] == production_machine_id, "available_colors"
                    ].values[0]
                ),
            },
        ]
        production_machine_object = {
            "id": object_id,
            "type": "production_machine",
            "attributes": production_machine_attributes,
            "relationships": create_object_relationships(
                object_type_list,
                agent_task_history_df,
                "task_parameters.machine_id",
                "production_machine",
                production_machine_id,
                game_index,
                object_id_dict,
                relationship_dict,
            ),
        }

        object_dict[
            "production_machine_"
            + str(production_machine_object_id_dict[production_machine_id])
        ] = object_id
        objects.append(production_machine_object)

    return object_dict, objects, game_index_dict, object_id_dict


def create_non_production_machine_object(
    object_type_list,
    dataframe,
    agent_task_history_df,
    shelf_slot_history_df,
    game_index,
    game_index_dict,
    object_id_dict,
    relationship_dict,
):
    """
    Create non-production machine objects for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains all machine IDs.
    :param agent_task_history_df: Dataframe that contains all object relationships.
    :param shelf_slot_history_df: Dataframe that contains all machine storage history.
    :param game_index: Last value of game object index.
    :param game_index_dict: Dictionary of the current index for each object, in order to keep them unique between games.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :param relationship_dict: Dictionary of relationships for each object.
    :return: object ID to robot ID dictionary, robot objects list.
    """
    dataframe = dataframe[dataframe["mtype"].isin(["BS", "DS", "SS"])]
    non_production_machine_list = sorted(dataframe["name"].unique())

    object_index = game_index_dict["non_production_machine_index"]
    object_dict = {}
    objects = []
    non_production_machine_object_id_dict = object_id_dict["non_production_machine"]
    for non_production_machine_id in non_production_machine_list:
        object_index += 1
        game_index_dict["non_production_machine_index"] = object_index
        object_id = "npm" + str(object_index)

        non_production_machine_attributes = [
            {
                "name": "machine_id",
                "value": "non_production_machine_"
                + str(non_production_machine_object_id_dict[non_production_machine_id]),
            },
            {
                "name": "type",
                "value": dataframe.loc[
                    dataframe["name"] == non_production_machine_id, "mtype"
                ].values[0],
            },
        ]
        shelf_slot_attributes = create_shelf_slot_attributes(
            shelf_slot_history_df, non_production_machine_id
        )
        if shelf_slot_attributes:
            non_production_machine_attributes.extend(shelf_slot_attributes)
        non_production_machine_object = {
            "id": object_id,
            "type": "non_production_machine",
            "attributes": non_production_machine_attributes,
            "relationships": create_object_relationships(
                object_type_list,
                agent_task_history_df,
                "task_parameters.machine_id",
                "non_production_machine",
                non_production_machine_id,
                game_index,
                object_id_dict,
                relationship_dict,
            ),
        }

        object_dict[
            "non_production_machine_"
            + str(non_production_machine_object_id_dict[non_production_machine_id])
        ] = object_id
        objects.append(non_production_machine_object)

    return object_dict, objects, game_index_dict, object_id_dict


def create_workpiece_object(
    object_type_list,
    dataframe,
    agent_task_history_df,
    game_index,
    game_index_dict,
    object_id_dict,
    relationship_dict,
):
    """
    Create workpiece objects for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains all workpiece IDs.
    :param agent_task_history_df: Dataframe that contains all object relationships.
    :param game_index: Last value of game object index.
    :param game_index_dict: Dictionary of the current index for each object, in order to keep them unique between games.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :param relationship_dict: Dictionary of relationships for each object.
    :return: object ID to robot ID dictionary, robot objects list.
    """
    agent_task_history_df_copy = agent_task_history_df.dropna(subset=["base_color"])
    workpiece_list = sorted(
        agent_task_history_df_copy["workpiece_name"].dropna().unique().tolist()
    )

    dataframe_latest = dataframe[dataframe["latest_data"]]
    remaining_ids = dataframe[~dataframe["name"].isin(dataframe_latest["name"])]
    dataframe_not_latest = remaining_ids.loc[
        remaining_ids.groupby("name")["start_time"].idxmax()
    ]
    dataframe = pd.concat([dataframe_latest, dataframe_not_latest])
    dataframe = dataframe.reset_index(drop=True)
    # workpiece_list = sorted(dataframe["name"].unique())

    object_index = game_index_dict["workpiece_index"]
    object_dict = {}
    objects = []
    workpiece_object_id_dict = object_id_dict["workpiece"]
    for workpiece_id in workpiece_list:
        object_index += 1
        game_index_dict["workpiece_index"] = object_index
        object_id = "w" + str(object_index)
        workpiece_object = {
            "id": object_id,
            "type": "workpiece",
            "attributes": [
                {
                    "name": "workpiece_id",
                    "value": "workpiece_" + str(workpiece_object_id_dict[workpiece_id]),
                },
                {
                    "name": "base_color",
                    "value": str(
                        dataframe.loc[
                            dataframe["name"] == workpiece_id, "base_color"
                        ].values[0]
                    ),
                },
                {
                    "name": "ring_colors",
                    "value": dataframe.loc[
                        dataframe["name"] == workpiece_id, "ring_colors"
                    ].values[0],
                },
                {
                    "name": "cap_color",
                    "value": str(
                        dataframe.loc[
                            dataframe["name"] == workpiece_id, "cap_color"
                        ].values[0]
                    ),
                },
            ],
            "relationships": create_object_relationships(
                object_type_list,
                agent_task_history_df,
                "workpiece_name",
                "workpiece",
                workpiece_id,
                game_index,
                object_id_dict,
                relationship_dict,
            ),
        }

        object_dict["workpiece_" + str(workpiece_object_id_dict[workpiece_id])] = (
            object_id
        )
        objects.append(workpiece_object)

    return object_dict, objects, game_index_dict, object_id_dict


def create_base_object(row, index_dict=None):
    """
    Create base workpiece state object.

    :param row: Dataframe row.
    :param index_dict: Workpiece state objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        base_index = 0
    else:
        base_index = index_dict["base_index"]

    object_dict = {}
    objects = []
    base_index += 1
    if index_dict:
        index_dict["base_index"] = base_index
    object_id = "b" + str(base_index)
    base_object = {
        "id": object_id,
        "type": "base",
        "attributes": [
            {
                "name": "workpiece_state_id",
                "value": "base_" + str(base_index),
            },
            {
                "name": "base_color",
                "value": row["base_color"],
            },
        ],
    }

    object_dict["base_" + str(base_index)] = object_id
    objects.append(base_object)
    return object_dict, objects, index_dict


def create_base_cap_object(row, index_dict=None):
    """
    Create base-cap workpiece state object.

    :param row: Dataframe row.
    :param index_dict: Workpiece state objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        base_cap_index = 0
    else:
        base_cap_index = index_dict["base_cap_index"]

    object_dict = {}
    objects = []
    base_cap_index += 1
    if index_dict:
        index_dict["base_cap_index"] = base_cap_index
    object_id = "bc" + str(base_cap_index)
    base_object = {
        "id": object_id,
        "type": "base_cap",
        "attributes": [
            {
                "name": "workpiece_state_id",
                "value": "base_cap_" + str(base_cap_index),
            },
            {
                "name": "base_color",
                "value": row["base_color"],
            },
            {
                "name": "cap_color",
                "value": row["cap_color"],
            },
        ],
    }

    object_dict["base_cap_" + str(base_cap_index)] = object_id
    objects.append(base_object)
    return object_dict, objects, index_dict


def create_base_ring_object(row, index_dict=None):
    """
    Create base-ring workpiece state object.

    :param row: Dataframe row.
    :param index_dict: Workpiece state objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        base_ring_index = 0
    else:
        base_ring_index = index_dict["base_ring_index"]

    object_dict = {}
    objects = []
    base_ring_index += 1
    if index_dict:
        index_dict["base_ring_index"] = base_ring_index
    object_id = "br" + str(base_ring_index)
    base_object = {
        "id": object_id,
        "type": "base_ring",
        "attributes": [
            {
                "name": "workpiece_state_id",
                "value": "base_ring_" + str(base_ring_index),
            },
            {
                "name": "base_color",
                "value": row["base_color"],
            },
            {
                "name": "ring_color",
                "value": ast.literal_eval(row["ring_colors"])[0],
            },
        ],
    }

    object_dict["base_ring_" + str(base_ring_index)] = object_id
    objects.append(base_object)
    return object_dict, objects, index_dict


def create_base_ring_cap_object(row, index_dict=None):
    """
    Create base-ring-cap workpiece state object.

    :param row: Dataframe row.
    :param index_dict: Workpiece state objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        base_ring_cap_index = 0
    else:
        base_ring_cap_index = index_dict["base_ring_cap_index"]

    object_dict = {}
    objects = []
    base_ring_cap_index += 1
    if index_dict:
        index_dict["base_ring_cap_index"] = base_ring_cap_index
    object_id = "brc" + str(base_ring_cap_index)
    base_object = {
        "id": object_id,
        "type": "base_ring_cap",
        "attributes": [
            {
                "name": "workpiece_state_id",
                "value": "base_ring_cap_" + str(base_ring_cap_index),
            },
            {
                "name": "base_color",
                "value": row["base_color"],
            },
            {
                "name": "ring_color",
                "value": ast.literal_eval(row["ring_colors"])[0],
            },
            {
                "name": "cap_color",
                "value": row["cap_color"],
            },
        ],
    }

    object_dict["base_ring_cap_" + str(base_ring_cap_index)] = object_id
    objects.append(base_object)
    return object_dict, objects, index_dict


def create_base_ring_ring_object(row, index_dict=None):
    """
    Create base-ring-ring workpiece state object.

    :param row: Dataframe row.
    :param index_dict: Workpiece state objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        base_ring_ring_index = 0
    else:
        base_ring_ring_index = index_dict["base_ring_ring_index"]

    object_dict = {}
    objects = []
    base_ring_ring_index += 1
    if index_dict:
        index_dict["base_ring_ring_index"] = base_ring_ring_index
    object_id = "brr" + str(base_ring_ring_index)
    base_object = {
        "id": object_id,
        "type": "base_ring_ring",
        "attributes": [
            {
                "name": "workpiece_state_id",
                "value": "base_ring_ring_" + str(base_ring_ring_index),
            },
            {
                "name": "base_color",
                "value": row["base_color"],
            },
            {
                "name": "ring_colors",
                "value": row["ring_colors"],
            },
        ],
    }

    object_dict["base_ring_ring_" + str(base_ring_ring_index)] = object_id
    objects.append(base_object)
    return object_dict, objects, index_dict


def create_base_ring_ring_cap_object(row, index_dict=None):
    """
    Create base-ring-ring-cap workpiece state object.

    :param row: Dataframe row.
    :param index_dict: Workpiece state objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        base_ring_ring_cap_index = 0
    else:
        base_ring_ring_cap_index = index_dict["base_ring_ring_cap_index"]

    object_dict = {}
    objects = []
    base_ring_ring_cap_index += 1
    if index_dict:
        index_dict["base_ring_ring_cap_index"] = base_ring_ring_cap_index
    object_id = "brrc" + str(base_ring_ring_cap_index)
    base_object = {
        "id": object_id,
        "type": "base_ring_ring_cap",
        "attributes": [
            {
                "name": "workpiece_state_id",
                "value": "base_ring_ring_cap_" + str(base_ring_ring_cap_index),
            },
            {
                "name": "base_color",
                "value": row["base_color"],
            },
            {
                "name": "ring_colors",
                "value": row["ring_colors"],
            },
            {
                "name": "cap_color",
                "value": row["cap_color"],
            },
        ],
    }

    object_dict["base_ring_ring_cap_" + str(base_ring_ring_cap_index)] = object_id
    objects.append(base_object)
    return object_dict, objects, index_dict


def create_base_ring_ring_ring_object(row, index_dict=None):
    """
    Create base-ring-ring-ring workpiece state object.

    :param row: Dataframe row.
    :param index_dict: Workpiece state objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        base_ring_ring_ring_index = 0
    else:
        base_ring_ring_ring_index = index_dict["base_ring_ring_ring_index"]

    object_dict = {}
    objects = []
    base_ring_ring_ring_index += 1
    if index_dict:
        index_dict["base_ring_ring_ring_index"] = base_ring_ring_ring_index
    object_id = "brrr" + str(base_ring_ring_ring_index)
    base_object = {
        "id": object_id,
        "type": "base_ring_ring_ring",
        "attributes": [
            {
                "name": "workpiece_state_id",
                "value": "base_ring_ring_ring_" + str(base_ring_ring_ring_index),
            },
            {
                "name": "base_color",
                "value": row["base_color"],
            },
            {
                "name": "ring_colors",
                "value": row["ring_colors"],
            },
        ],
    }

    object_dict["base_ring_ring_ring_" + str(base_ring_ring_ring_index)] = object_id
    objects.append(base_object)
    return object_dict, objects, index_dict


def create_base_ring_ring_ring_cap_object(row, index_dict=None):
    """
    Create base-ring-ring-ring-cap workpiece state object.

    :param row: Dataframe row.
    :param index_dict: Workpiece state objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        base_ring_ring_ring_cap_index = 0
    else:
        base_ring_ring_ring_cap_index = index_dict["base_ring_ring_ring_cap_index"]

    object_dict = {}
    objects = []
    base_ring_ring_ring_cap_index += 1
    if index_dict:
        index_dict["base_ring_ring_ring_cap_index"] = base_ring_ring_ring_cap_index
    object_id = "brrrc" + str(base_ring_ring_ring_cap_index)
    base_object = {
        "id": object_id,
        "type": "base_ring_ring_ring_cap",
        "attributes": [
            {
                "name": "workpiece_state_id",
                "value": "base_ring_ring_ring_cap_"
                + str(base_ring_ring_ring_cap_index),
            },
            {
                "name": "base_color",
                "value": row["base_color"],
            },
            {
                "name": "ring_colors",
                "value": row["ring_colors"],
            },
            {
                "name": "cap_color",
                "value": row["cap_color"],
            },
        ],
    }

    object_dict["base_ring_ring_ring_cap_" + str(base_ring_ring_ring_cap_index)] = (
        object_id
    )
    objects.append(base_object)
    return object_dict, objects, index_dict


def create_workpiece_state_object(dataframe, index_dict=None):
    """
    Create workpiece state object.

    :param dataframe: Dataframe that contains all workpiece states.
    :param index_dict: Workpiece state objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    objects = []
    object_dict = {}
    if "BASE_CLEAR" not in dataframe["base_color"].values:
        for index, row in dataframe.iterrows():
            obj_list = []
            obj_dict = {}
            if (
                pd.isna(row["base_color"]) == False
                and row["ring_colors"] == "[]"
                and pd.isna(row["cap_color"]) == True
            ):
                obj_dict, obj_list, index_dict = create_base_object(row, index_dict)
            elif (
                pd.isna(row["base_color"]) == False
                and row["ring_colors"] != "[]"
                and pd.isna(row["cap_color"]) == True
            ):
                if len(ast.literal_eval(row["ring_colors"])) == 1:
                    obj_dict, obj_list, index_dict = create_base_ring_object(
                        row, index_dict
                    )
                if len(ast.literal_eval(row["ring_colors"])) == 2:
                    obj_dict, obj_list, index_dict = create_base_ring_ring_object(
                        row, index_dict
                    )
                if len(ast.literal_eval(row["ring_colors"])) == 3:
                    obj_dict, obj_list, index_dict = create_base_ring_ring_ring_object(
                        row, index_dict
                    )
            elif (
                pd.isna(row["base_color"]) == False
                and pd.isna(row["cap_color"]) == False
            ):
                if len(ast.literal_eval(row["ring_colors"])) == 0:
                    obj_dict, obj_list, index_dict = create_base_cap_object(
                        row, index_dict
                    )
                if len(ast.literal_eval(row["ring_colors"])) == 1:
                    obj_dict, obj_list, index_dict = create_base_ring_cap_object(
                        row, index_dict
                    )
                if len(ast.literal_eval(row["ring_colors"])) == 2:
                    obj_dict, obj_list, index_dict = create_base_ring_ring_cap_object(
                        row, index_dict
                    )
                if len(ast.literal_eval(row["ring_colors"])) == 3:
                    obj_dict, obj_list, index_dict = (
                        create_base_ring_ring_ring_cap_object(row, index_dict)
                    )
            if obj_list:
                objects.extend(obj_list)
            if obj_dict:
                object_dict.update(obj_dict)
    else:
        for index, row in dataframe.iterrows():
            obj_list = []
            obj_dict = {}
            if (
                pd.isna(row["base_color"]) == False
                and pd.isna(row["cap_color"]) == False
            ):
                obj_dict, obj_list, index_dict = create_base_cap_object(row, index_dict)
            elif (
                pd.isna(row["base_color"]) == False
                and pd.isna(row["cap_color"]) == True
            ):
                obj_dict, obj_list, index_dict = create_base_object(row, index_dict)
            if obj_list:
                objects.extend(obj_list)
            if obj_dict:
                object_dict.update(obj_dict)
    return object_dict, objects, index_dict


def create_workpiece_state_relationships(
    object_type_list, dataframe, object_id, game_index, object_dict, object_list
):
    """
    Create object relationships for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains IDs and object relationships.
    :param object_id: Object ID value.
    :param game_index: Last value of game object index.
    :param object_dict: Dictionary of workpiece state objects.
    :param object_list: List of workpiece state objects.
    :return: Object relationship list.
    """
    dataframe = dataframe[dataframe["workpiece_name"] == object_id]
    relationships_dict = {}

    relationships = create_object_relationships(
        object_type_list,
        dataframe,
        "workpiece_name",
        "workpiece_state",
        object_id,
        game_index,
    )

    for index, object_item in enumerate(object_list):
        item_relationships = []
        for key, value in object_dict.items():
            if value != object_item["id"]:
                item_relationship = {
                    "objectId": key,
                    "qualifier": re.sub(r"_\d+$", "", key),
                }
                item_relationships.append(item_relationship)
        item_relationships.extend(relationships)
        object_item["relationships"] = item_relationships
        object_list[index] = object_item

    workpiece_state_relationships = []
    for key, value in object_dict.items():
        workpiece_state_relationship = {
            "objectId": key,
            "qualifier": re.sub(r"_\d+$", "", key),
        }
        workpiece_state_relationships.append(workpiece_state_relationship)

    relationships_dict["related_objects_" + object_id] = relationships
    relationships_dict["workpiece_state_objects_" + object_id] = (
        workpiece_state_relationships
    )

    return object_list, relationships_dict


def create_workpiece_state_objects(
    object_type_list, dataframe, game_index, game_index_dict, object_id_dict
):
    """
    Create workpiece objects for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains all workpiece states.
    :param game_index: Last value of game object index.
    :param game_index_dict: Dictionary of the current index for each object, in order to keep them unique between games.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :return: object ID to robot ID dictionary, robot objects list.
    """
    dataframe = dataframe.sort_values(by=["workpiece_name", "start_time"])
    workpiece_dataframe = dataframe[
        ["workpiece_name", "base_color", "ring_colors", "cap_color"]
    ]

    relationship_dict_workpiece_states = {}
    object_dict = {}
    objects = []
    for workpiece_id, workpiece_group in workpiece_dataframe.groupby("workpiece_name"):
        workpiece_group = workpiece_group.drop_duplicates()
        obj_dict, obj_list, game_index_dict = create_workpiece_state_object(
            workpiece_group, game_index_dict
        )
        obj_list, rel_dict = create_workpiece_state_relationships(
            object_type_list, dataframe, workpiece_id, game_index, obj_dict, obj_list
        )
        if obj_list:
            objects.extend(obj_list)
        if obj_dict:
            object_dict.update(obj_dict)
        if rel_dict:
            relationship_dict_workpiece_states.update(rel_dict)

    return (
        object_dict,
        objects,
        relationship_dict_workpiece_states,
        game_index_dict,
        object_id_dict,
    )


def create_material_base_object(base_list, index_dict=None):
    """
    Create base workpiece material object.

    :param base_list: List of material base objects.
    :param index_dict: Workpiece material objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        material_base_index = 0
    else:
        material_base_index = index_dict["material_base_index"]

    object_dict = {}
    objects = []
    material_base_index += 1
    if index_dict:
        index_dict["material_base_index"] = material_base_index
    object_id = "mb" + str(material_base_index)
    material_base_object = {
        "id": object_id,
        "type": "material_base",
        "attributes": [
            {
                "name": "material_base_id",
                "value": "material_base_" + str(material_base_index),
            },
            {
                "name": "material_base_color",
                "value": base_list[0],
            },
        ],
    }

    object_dict["material_base_" + str(material_base_index)] = object_id
    objects.append(material_base_object)
    return object_dict, objects, index_dict


def create_material_ring_object(ring_list, index_dict=None):
    """
    Create ring workpiece material object.

    :param ring_list: List of material ring objects.
    :param index_dict: Workpiece material objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        material_ring_index = 0
    else:
        material_ring_index = index_dict["material_ring_index"]

    object_dict = {}
    objects = []
    for ring_color in ring_list:
        material_ring_index += 1
        if index_dict:
            index_dict["material_ring_index"] = material_ring_index
        object_id = "mr" + str(material_ring_index)
        material_ring_object = {
            "id": object_id,
            "type": "material_ring",
            "attributes": [
                {
                    "name": "material_ring_id",
                    "value": "material_ring_" + str(material_ring_index),
                },
                {
                    "name": "material_ring_color",
                    "value": ring_color,
                },
            ],
        }

        object_dict["material_ring_" + str(material_ring_index)] = object_id
        objects.append(material_ring_object)
    return object_dict, objects, index_dict


def create_material_cap_object(cap_list, index_dict=None):
    """
    Create cap workpiece material object.

    :param cap_list: List of material cap objects.
    :param index_dict: Workpiece material objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    if index_dict is None or not index_dict:
        index_dict = {}
        material_cap_index = 0
    else:
        material_cap_index = index_dict["material_cap_index"]

    object_dict = {}
    objects = []
    material_cap_index += 1
    if index_dict:
        index_dict["material_cap_index"] = material_cap_index
    object_id = "mc" + str(material_cap_index)
    material_cap_object = {
        "id": object_id,
        "type": "material_cap",
        "attributes": [
            {
                "name": "material_cap_id",
                "value": "material_cap_" + str(material_cap_index),
            },
            {
                "name": "material_cap_color",
                "value": cap_list[0],
            },
        ],
    }

    object_dict["material_cap_" + str(material_cap_index)] = object_id
    objects.append(material_cap_object)
    return object_dict, objects, index_dict


def create_workpiece_material_object(dataframe, index_dict=None):
    """
    Create workpiece material object.

    :param dataframe: Dataframe that contains all workpiece materials.
    :param index_dict: Workpiece material objects index dictionary.
    :return: Object dictionary, object list and current index dictionary.
    """
    objects = []
    object_dict = {}

    base_list = pd.Series(dataframe["base_color"].unique()).dropna().tolist()
    ring_list_string = dataframe["ring_colors"].loc[
        dataframe["ring_colors"].str.len().idxmax()
    ]
    ring_list = ast.literal_eval(ring_list_string)
    cap_list = pd.Series(dataframe["cap_color"].unique()).dropna().tolist()

    if base_list:
        obj_dict, obj_list, index_dict = create_material_base_object(
            base_list, index_dict
        )
        if obj_list:
            objects.extend(obj_list)
        if obj_dict:
            object_dict.update(obj_dict)

    if ring_list:
        obj_dict, obj_list, index_dict = create_material_ring_object(
            ring_list, index_dict
        )
        if obj_list:
            objects.extend(obj_list)
        if obj_dict:
            object_dict.update(obj_dict)

    if cap_list:
        obj_dict, obj_list, index_dict = create_material_cap_object(
            cap_list, index_dict
        )
        if obj_list:
            objects.extend(obj_list)
        if obj_dict:
            object_dict.update(obj_dict)

    return object_dict, objects, index_dict


def create_workpiece_material_relationships(
    object_type_list, dataframe, object_id, game_index, object_dict, object_list
):
    """
    Create object relationships for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains IDs and object relationships.
    :param object_id: Object ID value.
    :param game_index: Last value of game object index.
    :param object_dict: Dictionary of workpiece material objects.
    :param object_list: List of workpiece material objects.
    :return: Object relationship list.
    """
    dataframe = dataframe[dataframe["workpiece_name"] == object_id]
    relationships_dict = {}

    relationships = create_object_relationships(
        object_type_list,
        dataframe,
        "workpiece_name",
        "workpiece_material",
        object_id,
        game_index,
    )

    for index, object_item in enumerate(object_list):
        item_relationships = []
        for key, value in object_dict.items():
            if value != object_item["id"]:
                item_relationship = {
                    "objectId": key,
                    "qualifier": re.sub(r"_\d+$", "", key),
                }
                item_relationships.append(item_relationship)
        item_relationships.extend(relationships)
        object_item["relationships"] = item_relationships
        object_list[index] = object_item

    workpiece_material_relationships = []
    for key, value in object_dict.items():
        workpiece_material_relationship = {
            "objectId": key,
            "qualifier": re.sub(r"_\d+$", "", key),
        }
        workpiece_material_relationships.append(workpiece_material_relationship)

    relationships_dict["related_objects_" + object_id] = relationships
    relationships_dict["workpiece_material_objects_" + object_id] = (
        workpiece_material_relationships
    )

    return object_list, relationships_dict


def create_workpiece_material_objects(
    object_type_list, dataframe, game_index, game_index_dict, object_id_dict
):
    """
    Create workpiece objects for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains all workpiece materials.
    :param game_index: Last value of game object index.
    :param game_index_dict: Dictionary of the current index for each object, in order to keep them unique between games.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :return: object ID to robot ID dictionary, robot objects list.
    """
    if dataframe.empty or "workpiece_name" not in dataframe.columns:
        return (
            {},
            [],
            {},
            game_index_dict,
            object_id_dict,
        )
    dataframe = dataframe.sort_values(by=["workpiece_name", "start_time"])
    workpiece_dataframe = dataframe[
        ["workpiece_name", "base_color", "ring_colors", "cap_color"]
    ]

    relationship_dict_workpiece_materials = {}
    object_dict = {}
    objects = []
    for workpiece_id, workpiece_group in workpiece_dataframe.groupby("workpiece_name"):
        workpiece_group = workpiece_group.drop_duplicates()
        obj_dict, obj_list, game_index_dict = create_workpiece_material_object(
            workpiece_group, game_index_dict
        )
        obj_list, rel_dict = create_workpiece_material_relationships(
            object_type_list, dataframe, workpiece_id, game_index, obj_dict, obj_list
        )
        if obj_list:
            objects.extend(obj_list)
        if obj_dict:
            object_dict.update(obj_dict)
        if rel_dict:
            relationship_dict_workpiece_materials.update(rel_dict)

    return (
        object_dict,
        objects,
        relationship_dict_workpiece_materials,
        game_index_dict,
        object_id_dict,
    )


def create_order_object(
    object_type_list,
    dataframe,
    agent_task_history_df,
    game_index,
    game_index_dict,
    object_id_dict,
    relationship_dict,
):
    """
    Create order objects for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param dataframe: Dataframe that contains all order IDs.
    :param agent_task_history_df: Dataframe that contains all object relationships.
    :param game_index: Last value of game object index.
    :param game_index_dict: Dictionary of the current index for each object, in order to keep them unique between games.
    :param object_id_dict: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    :param relationship_dict: Dictionary of relationships for each object.
    :return: object ID to robot ID dictionary, robot objects list.
    """
    order_list = sorted(dataframe["id"].unique())

    object_index = game_index_dict["order_index"]
    object_dict = {}
    objects = []
    order_object_id_dict = object_id_dict["order"]
    for order_id in order_list:
        object_index += 1
        game_index_dict["order_index"] = object_index
        object_id = "o" + str(object_index)
        order_object = {
            "id": object_id,
            "type": "order",
            "attributes": [
                {
                    "name": "order_id",
                    "value": "order_" + str(order_object_id_dict[order_id]),
                },
                {
                    "name": "base_color",
                    "value": dataframe.loc[
                        dataframe["id"] == order_id, "base_color"
                    ].values[0],
                },
                {
                    "name": "ring_colors",
                    "value": dataframe.loc[
                        dataframe["id"] == order_id, "ring_colors"
                    ].values[0],
                },
                {
                    "name": "cap_color",
                    "value": dataframe.loc[
                        dataframe["id"] == order_id, "cap_color"
                    ].values[0],
                },
                {
                    "name": "quantity_requested",
                    "value": int(
                        dataframe.loc[
                            dataframe["id"] == order_id, "quantity_requested"
                        ].values[0]
                    ),
                },
            ],
            "relationships": create_object_relationships(
                object_type_list,
                agent_task_history_df,
                "order_id",
                "order",
                order_id,
                game_index,
                object_id_dict,
                relationship_dict,
            ),
        }

        object_dict["order_" + str(order_object_id_dict[order_id])] = object_id
        objects.append(order_object)

    return object_dict, objects, game_index_dict, object_id_dict


def create_object_id_dict(
    object_type_list,
    game_index_dict,
    agent_task_history_df,
    machines_df,
    workpiece_history_df,
    orders_df,
):
    """
    Create dictionary of object IDs mapping the original object IDs to the game specific IDs.

    :param object_type_list: List of object type names.
    :param game_index_dict: Dictionary of the current index for each object, in order to keep them unique between games.
    :param agent_task_history_df: Dataframe that contains all object relationships.
    :param machines_df: Machine dataframe.
    :param workpiece_history_df: Workpiece history dataframe.
    :param orders_df: Orders dataframe.
    :return: Dictionary of object IDs mapping the original object IDs to the game specific IDs.
    """
    object_id_dict = {
        "robot": {},
        "machine": {},
        "production_machine": {},
        "non_production_machine": {},
        "workpiece": {},
        "workpiece_state": {},
        "workpiece_material": {},
        "order": {},
    }

    if "robot" in object_type_list:
        if not agent_task_history_df.empty and "robot_id" in agent_task_history_df.columns:
            robot_list = sorted(agent_task_history_df["robot_id"].unique())
            object_index = game_index_dict["robot_index"]
            object_id_dict = update_object_id_dict(
                object_id_dict, "robot", object_index, robot_list
            )
    if "machine" in object_type_list:
        machine_list = sorted(machines_df["name"].unique())
        object_index = game_index_dict["machine_index"]
        object_id_dict = update_object_id_dict(
            object_id_dict, "machine", object_index, machine_list
        )
    if "production_machine" in object_type_list:
        dataframe = machines_df[machines_df["mtype"].isin(["CS", "RS"])]
        production_machine_list = sorted(dataframe["name"].unique())
        object_index = game_index_dict["production_machine_index"]
        object_id_dict = update_object_id_dict(
            object_id_dict, "production_machine", object_index, production_machine_list
        )
    if "non_production_machine" in object_type_list:
        dataframe = machines_df[machines_df["mtype"].isin(["BS", "DS", "SS"])]
        non_production_machine_list = sorted(dataframe["name"].unique())
        object_index = game_index_dict["non_production_machine_index"]
        object_id_dict = update_object_id_dict(
            object_id_dict,
            "non_production_machine",
            object_index,
            non_production_machine_list,
        )
    if "workpiece" in object_type_list:
        # TODO: Decide if to use workpiece history or agent task history for complete list of workpieces.
        #  Example: game 66f4ba8211eccc672e5f2e13 and workpiece WP-gen2. While it is in workpiece history, it doesn't
        #           have a latest data flag.
        # dataframe = workpiece_history_df[workpiece_history_df["latest_data"]]
        # workpiece_list = sorted(dataframe["name"].unique())
        dataframe = agent_task_history_df.dropna(subset=["base_color"])
        workpiece_list = sorted(dataframe["workpiece_name"].dropna().unique().tolist())
        object_index = game_index_dict["workpiece_index"]
        object_id_dict = update_object_id_dict(
            object_id_dict, "workpiece", object_index, workpiece_list
        )
    if "workpiece_state" in object_type_list:
        print(1)
    if "workpiece_material" in object_type_list:
        print(1)
    if "order" in object_type_list:
        order_list = sorted(orders_df["id"].unique())
        object_index = game_index_dict["order_index"]
        object_id_dict = update_object_id_dict(
            object_id_dict, "order", object_index, order_list
        )

    return object_id_dict


create_object_functions = {
    "robot": create_robot_object,
    "machine": create_machine_object,
    "production_machine": create_production_machine_object,
    "non_production_machine": create_non_production_machine_object,
    "workpiece": create_workpiece_object,
    "workpiece_state": create_workpiece_state_objects,
    "workpiece_material": create_workpiece_material_objects,
    "order": create_order_object,
}


def create_objects(
    object_type_list,
    agent_task_history_df,
    machines_df,
    workpiece_history_df,
    orders_df,
    shelf_slot_history_df,
    game_index,
    game_index_dict,
    robot_history_df,
):
    """
    Create objects for objects key in JSONOCEL 2.0.

    :param object_type_list: List of object type names.
    :param agent_task_history_df: Agent task history dataframe.
    :param machines_df: Machine dataframe.
    :param workpiece_history_df: Workpiece history dataframe.
    :param orders_df: Orders dataframe.
    :param shelf_slot_history_df: Dataframe that contains all machine storage history.
    :param game_index: Last value of game object index.
    :param game_index_dict: Dictionary of the current index for each object, in order to keep them unique between games.
    :param robot_history_df: Robot history dataframe.
    :return: objects list and object ID to robot ID dictionary.
    """
    objects = []
    object_dict = {}
    relationship_dict = {}
    object_id_dict = create_object_id_dict(
        object_type_list,
        game_index_dict,
        agent_task_history_df,
        machines_df,
        workpiece_history_df,
        orders_df,
    )

    if "workpiece_state" in object_type_list:
        obj_dict, obj_list, rel_dict, game_index_dict, object_id_dict = (
            create_workpiece_state_objects(
                object_type_list,
                agent_task_history_df,
                game_index,
                game_index_dict,
                object_id_dict,
            )
        )
        if obj_list:
            objects.extend(obj_list)
        if obj_dict:
            object_dict.update(obj_dict)
        if rel_dict:
            relationship_dict.update(rel_dict)

    if "workpiece_material" in object_type_list:
        obj_dict, obj_list, rel_dict, game_index_dict, object_id_dict = (
            create_workpiece_material_objects(
                object_type_list,
                agent_task_history_df,
                game_index,
                game_index_dict,
                object_id_dict,
            )
        )
        if obj_list:
            objects.extend(obj_list)
        if obj_dict:
            object_dict.update(obj_dict)
        if rel_dict:
            relationship_dict.update(rel_dict)

    for object_type in object_type_list:
        if object_type in create_object_functions:
            create_func = create_object_functions[object_type]
            obj_list = []
            obj_dict = {}
            if object_type == "robot":
                obj_dict, obj_list, game_index_dict, object_id_dict = create_func(
                    object_type_list,
                    agent_task_history_df,
                    game_index,
                    game_index_dict,
                    object_id_dict,
                    relationship_dict,
                )
            elif object_type == "machine":
                obj_dict, obj_list, game_index_dict, object_id_dict = create_func(
                    object_type_list,
                    machines_df,
                    agent_task_history_df,
                    shelf_slot_history_df,
                    game_index,
                    game_index_dict,
                    object_id_dict,
                    relationship_dict,
                )
            elif object_type == "production_machine":
                obj_dict, obj_list, game_index_dict, object_id_dict = create_func(
                    object_type_list,
                    machines_df,
                    agent_task_history_df,
                    game_index,
                    game_index_dict,
                    object_id_dict,
                    relationship_dict,
                )
            elif object_type == "non_production_machine":
                obj_dict, obj_list, game_index_dict, object_id_dict = create_func(
                    object_type_list,
                    machines_df,
                    agent_task_history_df,
                    shelf_slot_history_df,
                    game_index,
                    game_index_dict,
                    object_id_dict,
                    relationship_dict,
                )
            elif object_type == "workpiece":
                # TODO: Check the workpiece attributes. In workpiece history they might have attributes that are missing
                #  in agent task history. Decide how to handle. Filtering for latest_data also leads to a mismatch
                #  between workpiece history and agent task history.
                obj_dict, obj_list, game_index_dict, object_id_dict = create_func(
                    object_type_list,
                    workpiece_history_df,
                    agent_task_history_df,
                    game_index,
                    game_index_dict,
                    object_id_dict,
                    relationship_dict,
                )
            elif object_type == "order":
                obj_dict, obj_list, game_index_dict, object_id_dict = create_func(
                    object_type_list,
                    orders_df,
                    agent_task_history_df,
                    game_index,
                    game_index_dict,
                    object_id_dict,
                    relationship_dict,
                )

            if obj_list:
                objects.extend(obj_list)
            if obj_dict:
                object_dict.update(obj_dict)

    game_dict, game_objects = create_game_object(objects, game_index)
    objects.extend(game_objects)
    object_dict.update(game_dict)

    return objects, object_dict, relationship_dict, object_id_dict
