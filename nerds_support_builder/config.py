import json, os, copy

# Fuzzy presets → numeric parameters
SUPPORT_PRESETS = {
    "light":  {"spacing_mm": 4.0, "max_count":  60, "r_base_mm": 0.4, "r_tip_mm": 0.12},
    "medium": {"spacing_mm": 3.0, "max_count": 100, "r_base_mm": 0.5, "r_tip_mm": 0.15},
    "dense":  {"spacing_mm": 2.0, "max_count": 200, "r_base_mm": 0.6, "r_tip_mm": 0.20},
    "heavy":  {"spacing_mm": 1.5,"max_count": 350, "r_base_mm": 0.7, "r_tip_mm": 0.25},
}

# Angled raft styles (thin/medium/thick) + legacy "simple"
RAFT_PRESETS = {
    "simple": {"style": "simple", "total_height_mm": 1.0, "top_mm": 1.0, "slope_mm": 0.0, "bottom_mm": 0.0, "margin_mm": 5.0},
    "thin":   {"style": "angled", "total_height_mm": 1.5, "top_mm": 0.4, "slope_mm": 0.9, "bottom_mm": 0.2, "margin_mm": 5.0},
    "medium": {"style": "angled", "total_height_mm": 2.5, "top_mm": 0.6, "slope_mm": 1.5, "bottom_mm": 0.4, "margin_mm": 5.0},
    "thick":  {"style": "angled", "total_height_mm": 3.5, "top_mm": 0.8, "slope_mm": 2.3, "bottom_mm": 0.4, "margin_mm": 6.0},
}

# Tilt fuzzy → degrees (applied about longest axis)
TILT_PRESETS = {
    "none":   {"angle_deg": 0},
    "low":    {"angle_deg": 10},
    "medium": {"angle_deg": 20},
    "high":   {"angle_deg": 30},
}

DEFAULTS = {
    "printer": "Generic Resin",
    "layer_height_mm": 0.05,
    "supports": {"density": "medium", **SUPPORT_PRESETS["medium"]},
    "raft":     {"style": "medium",  **RAFT_PRESETS["medium"]},
    "tilt":     {"level": "medium",  **TILT_PRESETS["medium"]},
    "lift_mm":  5.0
}

def _deepmerge(a, b):
    out = copy.deepcopy(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _deepmerge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out

def load_settings(path):
    if not path: return {}
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return {}

def resolve_config(settings_path, fuzzy_support, fuzzy_raft, fuzzy_tilt, verbose=False):
    # 1) start from built-in defaults
    cfg = copy.deepcopy(DEFAULTS)

    # 2) load external preset (hidden --settings), if any
    from_settings = load_settings(settings_path)
    if from_settings:
        cfg = _deepmerge(cfg, from_settings)

    # 3) apply fuzzy CLI overrides (convert to numeric presets)
    if fuzzy_support:
        dens = fuzzy_support
        cfg["supports"]["density"] = dens
        cfg["supports"] = {**cfg["supports"], **SUPPORT_PRESETS[dens]}
    if fuzzy_raft:
        rs = fuzzy_raft
        cfg["raft"]["style"] = rs
        cfg["raft"] = {**cfg["raft"], **RAFT_PRESETS[rs]}
    if fuzzy_tilt:
        tl = fuzzy_tilt
        cfg["tilt"]["level"] = tl
        cfg["tilt"] = {**cfg["tilt"], **TILT_PRESETS[tl]}

    # 4) never overwrite the provided preset file; always update local settings.json
    updated_path = "settings.json"
    try:
        with open(updated_path, "w") as f:
            json.dump(cfg, f, indent=2)
        updated = True
    except Exception:
        updated = False

    return cfg, (updated_path if updated else None)

