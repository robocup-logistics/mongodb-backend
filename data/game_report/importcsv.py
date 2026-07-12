import csv
import json
import ast
import sys
import re
from datetime import datetime

csv.field_size_limit(sys.maxsize)

FIELDS_TO_LITERAL_EVAL = [
    "agent_task_history",
    "config",
    "gamestate_history",
    "machine_history",
    "machines",
    "orders",
    "points",
    "report_version",
    "ring_specs",
    "robot_history",
    "shelf_slot_history",
    "teams",
    "workpiece_history",
]

# Felder, die Listen sein sollten (leere Werte → [] statt None)
LIST_FIELDS = [
    "agent_task_history",
    "gamestate_history",
    "machine_history",
    "robot_history",
    "shelf_slot_history",
    "workpiece_history",
    "teams",
    "orders",
    "machines",
    "points",
    "ring_specs",
]

# --- NEU: datetime(...) im String vor-evaluieren ---
_dt_call_re = re.compile(r"datetime\.datetime\(([^)]+)\)")

def _replace_datetime_calls(s: str) -> str:
    """Ersetzt datetime.datetime(...) in einem Python-Struct-String durch
    einen ISO-String in Quotes, so dass literal_eval danach klappt."""
    def _to_iso(m):
        parts = [int(x.strip()) for x in m.group(1).split(",")]
        # Teile: y, m, d, H, M, S[, micros]
        dt = datetime(*parts)
        return f"'{dt.isoformat()}Z'"
    return _dt_call_re.sub(_to_iso, s)

def try_parse(v):
    """Parst Strings wie '[{...}]' / '{...}', inkl. vorherigem datetime-Fix."""
    if v is None:
        return None
    v = v.strip()
    if not v or v.lower() in {"none", "null"}:
        return None
    # Vorverarbeitung: datetime.datetime(...) → 'ISO...Z'
    if ("datetime.datetime(" in v) and (v.startswith("[") or v.startswith("{")):
        v = _replace_datetime_calls(v)
    try:
        return ast.literal_eval(v)
    except Exception:
        return v

# --- REKURSIVE Konvertierung zu Mongo Extended JSON ---
_iso_re = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$")

def to_mongo_extjson(x):
    # Python native Typen:
    if isinstance(x, bool) or x is None:
        return x
    if isinstance(x, int):
        return {"$numberLong": str(x)}
    if isinstance(x, float):
        return x
    if isinstance(x, datetime):
        return {"$date": x.isoformat() + "Z"}
    if isinstance(x, list):
        return [to_mongo_extjson(i) for i in x]
    if isinstance(x, dict):
        return {str(k): to_mongo_extjson(v) for k, v in x.items()}
    # Strings:
    if isinstance(x, str):
        s = x.strip()
        # Long('123') → $numberLong
        m = re.fullmatch(r"Long\(['\"]?(\d+)['\"]?\)", s)
        if m:
            return {"$numberLong": m.group(1)}
        # reine Ganzzahl → $numberLong
        if s.isdigit():
            return {"$numberLong": s}
        # 'true'/'false' → bool (falls mal als Text auftritt)
        if s.lower() == "true":
            return True
        if s.lower() == "false":
            return False
        # ISO → $date
        if _iso_re.fullmatch(s):
            return {"$date": s}
        return s
    return x

def convert_id_field(clean_row):
    for key in ["_id", "id"]:
        if key in clean_row and clean_row[key]:
            val = str(clean_row[key]).strip()
            if len(val) == 24 and all(c in "0123456789abcdef" for c in val.lower()):
                clean_row["_id"] = {"$oid": val}
            else:
                clean_row["_id"] = val
            if key == "id":
                del clean_row["id"]
            break
    return clean_row

# --------------- MAIN ---------------
def run(input_csv, output_json):
    data = []
    with open(input_csv, encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="|")
        for row in reader:
            clean = {}
            for k, v in row.items():
                if v is None:
                    # Wenn es ein Listen-Feld ist, sollte None zu [] werden
                    if k in LIST_FIELDS:
                        clean[k] = to_mongo_extjson([])
                    else:
                        clean[k] = None
                    continue
                v = v.strip()
                # für Python-Strukturen (insb. gamestate_history, machine_history, ...) immer try_parse
                if k in FIELDS_TO_LITERAL_EVAL or v.startswith("[") or v.startswith("{"):
                    parsed = try_parse(v)
                    # Wenn es ein Listen-Feld ist und None zurückgegeben wurde (leerer String), 
                    # dann sollte es eine leere Liste sein
                    if parsed is None and k in LIST_FIELDS:
                        parsed = []
                    clean[k] = to_mongo_extjson(parsed)
                else:
                    clean[k] = to_mongo_extjson(v)
            # Fehlende Listen-Felder als leere Listen initialisieren
            for list_field in LIST_FIELDS:
                if list_field not in clean:
                    clean[list_field] = to_mongo_extjson([])
            clean = convert_id_field(clean)
            data.append(clean)

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"Export abgeschlossen: {len(data)} Zeilen → {output_json}")
    print("📦 gamestate_history & machine_history enthalten jetzt echte Objekte mit $date/$numberLong (kein Python-String mehr).")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Usage: python importcsv.py input.csv output.json")
        sys.exit(1)
    run(sys.argv[1], sys.argv[2])
