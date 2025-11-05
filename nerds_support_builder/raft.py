import numpy as np

def _rect(x0,y0,x1,y1,z):
    return [
        np.array([[x0,y0,z],[x1,y0,z],[x1,y1,z]]),
        np.array([[x0,y0,z],[x1,y1,z],[x0,y1,z]])
    ]

def build_raft_angled(xmin, ymin, xmax, ymax, z_top, total_h, top_h, slope_h, bot_h, margin, slope_inset=0.6):
    """
    Build a solid inward-sloped (\____/) raft with a *rounded outer edge* at the bottom
    for easier detachment from the build plate.
    """
    import numpy as np
    from math import cos, sin, pi

    z_bot = z_top - total_h

    # Top (wide) and bottom (narrow) footprints
    ox0, oy0 = xmin - margin, ymin - margin
    ox1, oy1 = xmax + margin, ymax + margin
    inset = slope_inset
    ix0, iy0 = ox0 + inset, oy0 + inset
    ix1, iy1 = ox1 - inset, oy1 - inset

    tris = []

    # --- Top flat
    tris += [
        np.array([[ox0, oy0, z_top], [ox1, oy0, z_top], [ox1, oy1, z_top]]),
        np.array([[ox0, oy0, z_top], [ox1, oy1, z_top], [ox0, oy1, z_top]])
    ]

    # --- Bottom flat
    tris += [
        np.array([[ix0, iy0, z_bot], [ix1, iy0, z_bot], [ix1, iy1, z_bot]]),
        np.array([[ix0, iy0, z_bot], [ix1, iy1, z_bot], [ix0, iy1, z_bot]])
    ]

    # --- Angled walls (\____/)
    tris += [
        # +X wall
        np.array([[ix1, iy0, z_bot], [ox1, oy0, z_top], [ox1, oy1, z_top]]),
        np.array([[ix1, iy0, z_bot], [ox1, oy1, z_top], [ix1, iy1, z_bot]]),
        # -X wall
        np.array([[ix0, iy0, z_bot], [ox0, oy1, z_top], [ox0, oy0, z_top]]),
        np.array([[ix0, iy0, z_bot], [ix0, iy1, z_bot], [ox0, oy1, z_top]]),
        # +Y wall
        np.array([[ix0, iy1, z_bot], [ox1, oy1, z_top], [ox0, oy1, z_top]]),
        np.array([[ix0, iy1, z_bot], [ix1, iy1, z_bot], [ox1, oy1, z_top]]),
        # -Y wall
        np.array([[ix0, iy0, z_bot], [ox0, oy0, z_top], [ox1, oy0, z_top]]),
        np.array([[ix0, iy0, z_bot], [ix1, iy0, z_bot], [ox1, oy0, z_top]])
    ]

    # --- Rounded outer edge (fillet ring)
    # approximate with quarter-circle arc of small radius at bottom outer corners
    corner_radius = 0.6
    steps = 5
    for s in range(steps):
        theta1 = (s / steps) * (pi / 2)
        theta2 = ((s + 1) / steps) * (pi / 2)
        z1 = z_bot + corner_radius * sin(theta1)
        z2 = z_bot + corner_radius * sin(theta2)
        r1 = corner_radius * (1 - cos(theta1))
        r2 = corner_radius * (1 - cos(theta2))
        fx0, fy0 = ox0 + r1, oy0 + r1
        fx1, fy1 = ox1 - r1, oy1 - r1
        gx0, gy0 = ox0 + r2, oy0 + r2
        gx1, gy1 = ox1 - r2, oy1 - r2
        tris += [
            np.array([[fx0, fy0, z1], [fx1, fy0, z1], [gx1, gy0, z2]]),
            np.array([[fx0, fy0, z1], [gx1, gy0, z2], [gx0, gy0, z2]]),
            np.array([[fx0, gy1, z1], [fx1, gy1, z1], [gx1, gy1, z2]]),
            np.array([[fx0, gy1, z1], [gx1, gy1, z2], [gx0, gy1, z2]])
        ]

    # --- Fill interior (solid body)
    n_fill_layers = max(1, int(total_h / 0.5))
    for i in range(1, n_fill_layers):
        z = z_bot + (i / n_fill_layers) * total_h
        t = (z - z_bot) / (z_top - z_bot)
        k = inset * (1 - t)
        fx0, fy0 = ox0 + k, oy0 + k
        fx1, fy1 = ox1 - k, oy1 - k
        tris += [
            np.array([[fx0, fy0, z], [fx1, fy0, z], [fx1, fy1, z]]),
            np.array([[fx0, fy0, z], [fx1, fy1, z], [fx0, fy1, z]])
        ]

    return tris

def build_raft_simple(xmin, ymin, xmax, ymax, z_top, total_h, margin):
    z_bot = z_top - total_h
    ox0, oy0 = xmin - margin, ymin - margin
    ox1, oy1 = xmax + margin, ymax + margin
    return _rect(ox0, oy0, ox1, oy1, z_bot) + _rect(ox0, oy0, ox1, oy1, z_top)

def generate_raft(raft_cfg, bbox_min, bbox_max, z_top):
    xmin, ymin, _ = bbox_min
    xmax, ymax, _ = bbox_max
    style = raft_cfg["style"]
    total = raft_cfg["total_height_mm"]
    margin = raft_cfg["margin_mm"]

    if style == "simple":
        return build_raft_simple(xmin, ymin, xmax, ymax, z_top, total, margin)

    # angled styles
    top_h   = raft_cfg["top_mm"]
    slope_h = raft_cfg["slope_mm"]
    bot_h   = raft_cfg["bottom_mm"]
    return build_raft_angled(xmin, ymin, xmax, ymax, z_top, total, top_h, slope_h, bot_h, margin)

