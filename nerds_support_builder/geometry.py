import numpy as np
from math import sin, cos, radians

def read_ascii_stl_triangles(path):
    tris, cur = [], []
    with open(path, "r", errors="ignore") as f:
        for line in f:
            p = line.strip().split()
            if p and p[0].lower() == "vertex":
                cur.append(np.array([float(p[1]), float(p[2]), float(p[3])], dtype=float))
                if len(cur) == 3:
                    tris.append(np.array(cur, dtype=float))
                    cur = []
    if not tris:
        raise RuntimeError("No triangles parsed; ensure ASCII STL.")
    return tris

def write_ascii_stl(path, triangles, solid_name="solid"):
    with open(path, "w") as f:
        f.write(f"solid {solid_name}\n")
        for tri in triangles:
            v1, v2, v3 = tri
            n = np.cross(v2 - v1, v3 - v1)
            norm = np.linalg.norm(n)
            n = n / norm if norm != 0 else np.array([0,0,0], float)
            f.write(f"  facet normal {n[0]:.6e} {n[1]:.6e} {n[2]:.6e}\n")
            f.write("    outer loop\n")
            for v in (v1, v2, v3):
                f.write(f"      vertex {v[0]:.6e} {v[1]:.6e} {v[2]:.6e}\n")
            f.write("    endloop\n")
            f.write("  endfacet\n")
        f.write(f"endsolid {solid_name}\n")

def append_ascii_stl(path, triangles, solid_name="solid"):
    with open(path, "a") as f:
        f.write(f"solid {solid_name}\n")
        for tri in triangles:
            v1, v2, v3 = tri
            n = np.cross(v2 - v1, v3 - v1)
            norm = np.linalg.norm(n)
            n = n / norm if norm != 0 else np.array([0,0,0], float)
            f.write(f"  facet normal {n[0]:.6e} {n[1]:.6e} {n[2]:.6e}\n")
            f.write("    outer loop\n")
            for v in (v1, v2, v3):
                f.write(f"      vertex {v[0]:.6e} {v[1]:.6e} {v[2]:.6e}\n")
            f.write("    endloop\n")
            f.write("  endfacet\n")
        f.write(f"endsolid {solid_name}\n")

def bbox(tris):
    pts = np.vstack(tris)
    mn = pts.min(axis=0)
    mx = pts.max(axis=0)
    return mn, mx

def rotate_axis(tris, axis, angle_deg):
    ang = radians(angle_deg)
    c, s = cos(ang), sin(ang)
    R = np.eye(3)
    if axis.lower() == "x":
        R = np.array([[1,0,0],[0,c,-s],[0,s,c]], float)
    elif axis.lower() == "y":
        R = np.array([[c,0,s],[0,1,0],[-s,0,c]], float)
    else:
        R = np.array([[c,-s,0],[s,c,0],[0,0,1]], float)
    out = []
    for tri in tris:
        out.append(np.dot(tri, R.T))
    return out

def translate(tris, vec):
    out = []
    v = np.array(vec, float)
    for t in tris:
        out.append(t + v)
    return out

def ray_triangle_intersect(orig, d, tri):
    v0, v1, v2 = tri
    eps = 1e-8
    e1 = v1 - v0
    e2 = v2 - v0
    pvec = np.cross(d, e2)
    det  = float(np.dot(e1, pvec))
    if abs(det) < eps: return None
    invd = 1.0 / det
    tvec = orig - v0
    u = float(np.dot(tvec, pvec)) * invd
    if u < 0 or u > 1: return None
    qvec = np.cross(tvec, e1)
    v = float(np.dot(d, qvec)) * invd
    if v < 0 or u + v > 1: return None
    t = float(np.dot(e2, qvec)) * invd
    if t < eps: return None
    hit = orig + t * d
    return hit, t

