from .geometry import bbox, rotate_axis

def detect_long_axis(tris):
    mn, mx = bbox(tris)
    ext = mx - mn
    if ext[0] >= ext[1] and ext[0] >= ext[2]:
        return "x", ext
    elif ext[1] >= ext[0] and ext[1] >= ext[2]:
        return "y", ext
    else:
        return "z", ext

def apply_tilt_fuzzy(tris, tilt_cfg, verbose=False):
    axis, ext = detect_long_axis(tris)
    # We tilt about the longest *horizontal* axis; if it's Z, fallback to X
    tilt_axis = axis if axis in ("x","y") else "x"
    angle = tilt_cfg.get("angle_deg", 20)
    if angle == 0:
        return tris, tilt_axis, 0
    rotated = rotate_axis(tris, tilt_axis, angle)
    return rotated, tilt_axis, angle

