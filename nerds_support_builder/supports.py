import numpy as np
from .geometry import ray_triangle_intersect

def _tapered_pillar(base, top, r_base, r_tip, nsides=10):
    tris = []
    x0,y0,z0 = base; x1,y1,z1 = top
    ang = np.linspace(0, 2*np.pi, nsides, endpoint=False)
    ring0 = np.array([[x0 + r_base*np.cos(a), y0 + r_base*np.sin(a), z0] for a in ang])
    ring1 = np.array([[x1 + r_tip *np.cos(a), y1 + r_tip *np.sin(a), z1] for a in ang])
    for i in range(nsides):
        j = (i+1) % nsides
        tris.append(np.array([ring0[i], ring0[j], ring1[j]]))
        tris.append(np.array([ring0[i], ring1[j], ring1[i]]))
    # base cap
    c0 = np.array([x0,y0,z0])
    for i in range(1, nsides-1):
        tris.append(np.array([c0, ring0[i], ring0[i+1]]))
    return tris

def generate_supports(tris, bbox_min, bbox_max, z_raft_top, cfg, verbose=False):
    # Precompute per-triangle bbox + normal-z
    arr = np.array(tris)
    v10 = arr[:,1,:] - arr[:,0,:]
    v20 = arr[:,2,:] - arr[:,0,:]
    normals = np.cross(v10, v20)
    norms = np.linalg.norm(normals, axis=1)
    nz = np.divide(normals[:,2], norms, out=np.zeros_like(norms), where=norms!=0)

    xmin_t = arr[:,:,0].min(axis=1); xmax_t = arr[:,:,0].max(axis=1)
    ymin_t = arr[:,:,1].min(axis=1); ymax_t = arr[:,:,1].max(axis=1)
    zmax_t = arr[:,:,2].max(axis=1)

    xmin, ymin, _ = bbox_min
    xmax, ymax, _ = bbox_max

    spacing = cfg["spacing_mm"]
    xs = np.arange(xmin, xmax + 0.1, spacing)
    ys = np.arange(ymin, ymax + 0.1, spacing)
    origin_z = z_raft_top + 0.1
    d_up = np.array([0.0, 0.0, 1.0])

    rng = np.random.default_rng(9876)
    targets = []
    for x in xs:
        for y in ys:
            px = x + float(rng.uniform(-0.4, 0.4))
            py = y + float(rng.uniform(-0.4, 0.4))
            if px < xmin - 0.5 or px > xmax + 0.5 or py < ymin - 0.5 or py > ymax + 0.5:
                continue
            mask = (xmin_t<=px)&(xmax_t>=px)&(ymin_t<=py)&(ymax_t>=py)&(zmax_t>origin_z)&(nz<-0.1)
            cand = np.where(mask)[0]
            if cand.size == 0:
                continue
            origin = np.array([px, py, origin_z])
            closest_hit, closest_t = None, 1e9
            for idx in cand:
                hit = ray_triangle_intersect(origin, d_up, arr[idx])
                if hit is None: continue
                h, t = hit
                if t < closest_t:
                    closest_t, closest_hit = t, h
            if closest_hit is not None:
                targets.append(closest_hit)

    # limit count
    maxc = cfg["max_count"]
    if len(targets) > maxc:
        idxs = np.linspace(0, len(targets)-1, maxc).astype(int)
        targets = [targets[i] for i in idxs]

    # build pillars
    pillars = []
    r_base = cfg["r_base_mm"]
    r_tip  = cfg["r_tip_mm"]
    for hit in targets:
        base = np.array([hit[0], hit[1], z_raft_top])
        tipz = hit[2] - 0.3
        if tipz <= z_raft_top + 0.5:
            tipz = hit[2] - 0.15
        top = np.array([hit[0], hit[1], tipz])
        pillars += _tapered_pillar(base, top, r_base, r_tip, nsides=10)

    return pillars, len(targets)

