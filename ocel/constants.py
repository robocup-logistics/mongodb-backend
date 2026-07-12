"""
constants.py.

This file contains constants used for data transformation and event log extraction.
"""

import os

"""Relevant paths."""
CURRENT_DIRECTORY = os.path.abspath(".")
EVENT_LOG_DIRECTORY = os.path.join(CURRENT_DIRECTORY, "data/event_log")
GAME_REPORT_DIRECTORY = "data/game_report"
TRANSFORMED_DIRECTORY = os.path.join(CURRENT_DIRECTORY, "data/transformed")
OBJECT_CENTRIC_EVENT_LOG_DIRECTORY = os.path.join(
    CURRENT_DIRECTORY, "data/object_centric_event_log"
)
KPI_CALC_OUT_DIRECTORY = os.path.join(
    CURRENT_DIRECTORY, "data/kpi_calc_out"
)
KPI_CALC_OUT_WITH_EXPECTED_DIRECTORY = os.path.join(
    CURRENT_DIRECTORY, "data/kpi_calc_out_with_expected"
)
PROCESS_DIRECTORY = os.path.join(CURRENT_DIRECTORY, "../../data/process")
PROCESS_OBJECTS_DIRECTORY = os.path.join(
    CURRENT_DIRECTORY, "../../data/process/objects"
)

"""Event Log Constants."""
CASE_ATTRIBUTE = "case:concept:name"
TIMESTAMP_ATTRIBUTE = "time:timestamp"
CONCEPT_ATTRIBUTE = "concept:name"
