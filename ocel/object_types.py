"""
object_types.py.

This script contains all the object type definitions, which can be used to create different types of RCLL OCELs.
"""


def init_object_type_game():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "game",
        "attributes": [{"name": "game_id", "type": "string"}],
    }

    return object_type


def init_object_type_robot():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "robot",
        "attributes": [{"name": "robot_id", "type": "string"}],
    }

    return object_type


def init_object_type_machine():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "machine",
        "attributes": [
            {"name": "machine_id", "type": "string"},
            {"name": "type", "type": "string"},
            {"name": "available_colors", "type": "string"},
            {"name": "shelf_slot_content", "type": "string"},
        ],
    }

    return object_type


def init_object_type_production_machine():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "production_machine",
        "attributes": [
            {"name": "machine_id", "type": "string"},
            {"name": "type", "type": "string"},
            {"name": "available_colors", "type": "string"},
        ],
    }

    return object_type


def init_object_type_non_production_machine():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "non_production_machine",
        "attributes": [
            {"name": "machine_id", "type": "string"},
            {"name": "type", "type": "string"},
            {"name": "shelf_slot_content", "type": "string"},
        ],
    }

    return object_type


def init_object_type_workpiece():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "workpiece",
        "attributes": [
            {"name": "workpiece_id", "type": "string"},
            {"name": "base_color", "type": "string"},
            {"name": "ring_colors", "type": "string"},
            {"name": "cap_color", "type": "string"},
        ],
    }

    return object_type


def init_object_type_base():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "base",
        "attributes": [
            {"name": "workpiece_state_id", "type": "string"},
            {"name": "base_color", "type": "string"},
        ],
    }

    return object_type


def init_object_type_base_cap():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "base_cap",
        "attributes": [
            {"name": "workpiece_state_id", "type": "string"},
            {"name": "base_color", "type": "string"},
            {"name": "cap_color", "type": "string"},
        ],
    }

    return object_type


def init_object_type_base_ring():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "base_ring",
        "attributes": [
            {"name": "workpiece_state_id", "type": "string"},
            {"name": "base_color", "type": "string"},
            {"name": "ring_color", "type": "string"},
        ],
    }

    return object_type


def init_object_type_base_ring_cap():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "base_ring_cap",
        "attributes": [
            {"name": "workpiece_state_id", "type": "string"},
            {"name": "base_color", "type": "string"},
            {"name": "ring_color", "type": "string"},
            {"name": "cap_color", "type": "string"},
        ],
    }

    return object_type


def init_object_type_base_ring_ring():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "base_ring_ring",
        "attributes": [
            {"name": "workpiece_state_id", "type": "string"},
            {"name": "base_color", "type": "string"},
            {"name": "ring_colors", "type": "string"},
        ],
    }

    return object_type


def init_object_type_base_ring_ring_cap():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "base_ring_ring_cap",
        "attributes": [
            {"name": "workpiece_state_id", "type": "string"},
            {"name": "base_color", "type": "string"},
            {"name": "ring_colors", "type": "string"},
            {"name": "cap_color", "type": "string"},
        ],
    }

    return object_type


def init_object_type_base_ring_ring_ring():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "base_ring_ring_ring",
        "attributes": [
            {"name": "workpiece_state_id", "type": "string"},
            {"name": "base_color", "type": "string"},
            {"name": "ring_colors", "type": "string"},
        ],
    }

    return object_type


def init_object_type_base_ring_ring_ring_cap():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "base_ring_ring_ring_cap",
        "attributes": [
            {"name": "workpiece_state_id", "type": "string"},
            {"name": "base_color", "type": "string"},
            {"name": "ring_colors", "type": "string"},
            {"name": "cap_color", "type": "string"},
        ],
    }

    return object_type


def init_object_type_material_base():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "material_base",
        "attributes": [
            {"name": "material_base_id", "type": "string"},
            {"name": "material_base_color", "type": "string"},
        ],
    }

    return object_type


def init_object_type_material_ring():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "material_ring",
        "attributes": [
            {"name": "material_ring_id", "type": "string"},
            {"name": "material_ring_color", "type": "string"},
        ],
    }

    return object_type


def init_object_type_material_cap():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "material_cap",
        "attributes": [
            {"name": "material_cap_id", "type": "string"},
            {"name": "material_cap_color", "type": "string"},
        ],
    }

    return object_type


def init_object_type_order():
    """
    Initialise objectType for JSONOCEL 2.0.

    :return: objectType dict.
    """
    object_type = {
        "name": "order",
        "attributes": [
            {"name": "order_id", "type": "string"},
            {"name": "base_color", "type": "string"},
            {"name": "ring_colors", "type": "string"},
            {"name": "cap_color", "type": "string"},
            {"name": "quantity_requested", "type": "integer"},
        ],
    }

    return object_type


object_type_map = {
    "game": init_object_type_game,
    "robot": init_object_type_robot,
    "machine": init_object_type_machine,
    "production_machine": init_object_type_production_machine,
    "non_production_machine": init_object_type_non_production_machine,
    "workpiece": init_object_type_workpiece,
    "base": init_object_type_base,
    "base_cap": init_object_type_base_cap,
    "base_ring": init_object_type_base_ring,
    "base_ring_cap": init_object_type_base_ring_cap,
    "base_ring_ring": init_object_type_base_ring_ring,
    "base_ring_ring_cap": init_object_type_base_ring_ring_cap,
    "base_ring_ring_ring": init_object_type_base_ring_ring_ring,
    "base_ring_ring_ring_cap": init_object_type_base_ring_ring_ring_cap,
    "material_base": init_object_type_material_base,
    "material_ring": init_object_type_material_ring,
    "material_cap": init_object_type_material_cap,
    "order": init_object_type_order,
}

workpiece_state_map = {
    "base": init_object_type_base,
    "base_cap": init_object_type_base_cap,
    "base_ring": init_object_type_base_ring,
    "base_ring_cap": init_object_type_base_ring_cap,
    "base_ring_ring": init_object_type_base_ring_ring,
    "base_ring_ring_cap": init_object_type_base_ring_ring_cap,
    "base_ring_ring_ring": init_object_type_base_ring_ring_ring,
    "base_ring_ring_ring_cap": init_object_type_base_ring_ring_ring_cap,
}

workpiece_material_map = {
    "material_base": init_object_type_material_base,
    "material_ring": init_object_type_material_ring,
    "material_cap": init_object_type_material_cap,
}


def combine_object_types(object_type_list):
    """
    Create object types list for a given object type configuration.

    :param object_type_list: List of object type names.
    :return: List of object types.
    """
    object_types = []

    for object_type in object_type_list:
        if object_type in object_type_map:
            result = object_type_map[object_type]()
            object_types.append(result)

    if "workpiece_state" in object_type_list:
        for object_type in workpiece_state_map:
            result = workpiece_state_map[object_type]()
            object_types.append(result)

    if "workpiece_material" in object_type_list:
        for object_type in workpiece_material_map:
            result = workpiece_material_map[object_type]()
            object_types.append(result)

    return object_types


if __name__ == "__main__":
    test_object_type_list = ["game", "order", "workpiece_material"]
    test_object_types = combine_object_types(test_object_type_list)
    print(test_object_types)
