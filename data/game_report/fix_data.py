import re
from pymongo import MongoClient

INT_RE   = re.compile(r"^-?\d+$")
FLOAT_RE = re.compile(r"^-?\d+\.\d+$")

def to_int(x):
    if isinstance(x, int): return x
    if isinstance(x, str) and INT_RE.fullmatch(x): return int(x)
    return x

def to_float(x):
    if isinstance(x, float): return x
    if isinstance(x, int):   return float(x)
    if isinstance(x, str) and (FLOAT_RE.fullmatch(x) or INT_RE.fullmatch(x)):
        try: return float(x)
        except ValueError: pass
    return x

def to_bool(x):
    if isinstance(x, bool): return x
    if isinstance(x, str):
        lx = x.strip().lower()
        if lx == "true":  return True
        if lx == "false": return False
    return x

def to_int_pair_list(x):
    if isinstance(x, list) and len(x) == 2:
        return [to_int(x[0]), to_int(x[1])]
    return x

def normalize_gamestate_fields(g):
    out = dict(g)
    # Strings sicherstellen
    for k in ("refbox_mode","state","prev_state","phase","prev_phase"):
        if k in out: out[k] = "" if out[k] is None else str(out[k])

    if "teams" in out and isinstance(out["teams"], list):
        out["teams"] = ["" if t is None else str(t) for t in out["teams"]]

    # Booleans/Zahlen normalisieren
    if "over_time"      in out: out["over_time"]      = to_bool(out["over_time"])
    if "field_height"   in out: out["field_height"]   = to_int(out["field_height"])
    if "field_width"    in out: out["field_width"]    = to_int(out["field_width"])
    if "field_mirrored" in out: out["field_mirrored"] = to_bool(out["field_mirrored"])
    if "game_time"      in out: out["game_time"]      = to_float(out["game_time"])
    if "cont_time"      in out: out["cont_time"]      = to_float(out["cont_time"])

    for k in ("points","start_time","end_time","last_time"):
        if k in out: out[k] = to_int_pair_list(out[k])

    return out

def main():
    client = MongoClient("mongodb://localhost:27017/")
    col = client.rcll.game_report

    fixed = 0
    scanned = 0

    for doc in col.find({}):
        scanned += 1

        flat = {}
        unset_paths = {}
        for k, v in doc.items():
            if isinstance(k, str) and k.startswith("gamestate."):
                subkey = k.split(".", 1)[1]
                flat[subkey] = v
                unset_paths[k] = ""   # später per $unset entfernen

        base = {}
        if isinstance(doc.get("gamestate"), dict):
            base.update(doc["gamestate"])

        if not flat and not base:
            continue

        merged = dict(base)
        merged.update(flat)
        normalized = normalize_gamestate_fields(merged)

        need_set   = ("gamestate" not in doc) or (doc["gamestate"] != normalized)
        need_unset = bool(unset_paths)

        if need_unset or need_set:
            new_doc = {k: v for k, v in doc.items() if not k.startswith("gamestate.")}

            new_doc["gamestate"] = normalized

            new_doc["_id"] = doc["_id"]

            col.replace_one({"_id": doc["_id"]}, new_doc)
            fixed += 1


if __name__ == "__main__":
    main()
