"""
utils.py.

This script contains utils functions used for data transformation and event log extraction.
"""

import json
from datetime import datetime, timedelta
from os import times

import jsonschema
import pm4py
from jsonschema import validate


def get_current_datetime_string():
    """
    Get current datetime as a string.

    :return: String of current datetime.
    """
    current_datetime = datetime.now()
    current_datetime = current_datetime.strftime("%Y_%m_%d_%H_%M_%S")

    return current_datetime


def add_second_to_time_string(datetime_string):
    timestamp = datetime.strptime(datetime_string, "%Y-%m-%dT%H:%M:%SZ")
    timestamp = timestamp + timedelta(seconds=1)
    timestamp = timestamp.strftime("%Y-%m-%dT%H:%M:%SZ")

    return timestamp


def get_unique_dict_list(list_of_dicts):
    unique_dict_list = []
    for item in list_of_dicts:
        if item not in unique_dict_list:
            unique_dict_list.append(item)

    return unique_dict_list


def filter_ocel_objects(ocel, object_type_list):
    """
    Filter the object-centric event log on the provided object attributes values.

    :param ocel: Object-centric event log.
    :param object_type_list: List of object types to keep in the OCEL.
    :return: Object-centric event log filtered by object type.
    """
    filtered_ocel = pm4py.filter_ocel_object_attribute(
        ocel, "ocel:type", object_type_list
    )

    return filtered_ocel


def validate_jsonocel(json_data):
    """
    Validate JSON data against jsonschema.

    :param json_data: JSONOCEL file.
    :return: None.
    """
    # Load the JSON schema file
    with open("ocel20-schema-json.json", "r") as file:
        schema = json.load(file)

    # Validate the JSON data against the schema
    try:
        validate(instance=json_data, schema=schema)
        print("JSON is valid.")
    except jsonschema.exceptions.ValidationError as err:
        print("JSON is invalid.")
        print(err.message)
        print("Error at path: {}".format("/".join(map(str, err.path))))
        print("Schema path: {}".format("/".join(map(str, err.schema_path))))
        print("Failed validation keyword: {}".format(err.validator))
        print("Schema definition causing the error: {}".format(err.schema))


def create_shelf_slot_attributes(shelf_slot_history_df, machine_id):
    """
    Create shelf slot attributes for machine object.

    :param shelf_slot_history_df: Dataframe that contains all machine storage history.
    :param machine_id: Machine ID.
    :return: Shelf slot attributes as a string of dictionaries.
    """
    required_cols = {"is_filled", "name", "time", "shelf", "slot", "description"}
    if shelf_slot_history_df.empty or not required_cols.issubset(set(shelf_slot_history_df.columns)):
        return [{"name": "shelf_slot_content", "value": ""}]

    shelf_slot_history_df = shelf_slot_history_df[
        (shelf_slot_history_df["is_filled"] == True)
        & (shelf_slot_history_df["name"] == machine_id)
    ]

    attributes = []
    if not shelf_slot_history_df.empty:
        for index, row in shelf_slot_history_df.iterrows():
            timestamp = row["time"]
            timestamp = tuple(map(int, timestamp.split(", ")))
            timestamp = datetime(*timestamp)
            timestamp = timestamp.strftime("%Y-%m-%dT%H:%M:%SZ")

            attribute = [
                {
                    "name": "shelf_slot_content",
                    "value": str(row["shelf"])
                    + " "
                    + str(row["slot"])
                    + " "
                    + row["description"],
                    "time": timestamp,
                },
            ]
            attributes.extend(attribute)
    else:
        attribute = [
            {"name": "shelf_slot_content", "value": ""},
        ]
        attributes.extend(attribute)
    return attributes
