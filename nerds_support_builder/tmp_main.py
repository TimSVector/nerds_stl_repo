import argparse, os, sys
from argparse import SUPPRESS

from .config   import resolve_config
from .geometry import read_ascii_stl_triangles, write_ascii_stl, append_ascii_stl, bbox, translate
from .tilt     import apply_tilt_fuzzy
from .raft     import generate_raft
from .supports import generate_supports
from .progress import Progress
from .summary  import print_verbose_config, print_finish

def build_argparser():
    p = argparse.ArgumentParser(
        prog="nerds_support_builder",
        description="Generate angled raft + tree-style supports for resin prints (fuzzy options)."
    )
    p.add_argument("input_stl", help="Input ASCII STL (your cluster model).")
    p.add_argument("--out", default=None, help="Output STL filename (default: <input>_supported.stl)")
    p.add_argument("--support", choices=["light","medium","dense","heavy"], default="medium",
                   help="Support density (default: medium)")
    p.add_argument("--raft", choices=["simple","thin","medium","thick"], default="medium",
                   help="Raft style and thickness (default: medium)")
    p.add_argument("--tilt", choices=["none","low","medium","high"], default="medium",
                   help="Tilt level along the long axis (default: medium)")
    p.add_argument("--verbose", action="store_true", help="Verbose output (debug + pretty JSON).")
    # Hidden power-user flag for printer presets; not shown in -h
    p.add_argument("--settings", default=None, help=SUPPRESS)
    return p

def main():
    args = build_argparser().parse_args()
    prog = Progress(verbose=args.verbose)

    # Resolve configuration (fuzzy + optional preset), always update local settings.json
    cfg, settings_written = resolve_config(args.settings, args.support, args.raft, args.tilt, verbose=args.verbose)
    prog.step(10, "Configuration loaded")

    # Read model
    tris = read_ascii_stl_triangles(args.input_stl)
    mn, mx = bbox(tris)
    # Lift: ensure bottom sits lift_mm above raft top; we'll place raft under model using bbox Z
    lift = cfg.get("lift_mm", 5.0)
    zmin = mn[2]
    z_raft_top = zmin - lift
    prog.step(20, f"Model triangles parsed")

    # Apply tilt along long axis
    tris, tilt_axis, tilt_angle = apply_tilt_fuzzy(tris, cfg["tilt"], verbose=args.verbose)
    # After tilt, recompute bbox (it may change)
    mn, mx = bbox(tris)

    # Place raft resting on Z=0
    z_raft_top = 0 + total_raft_height
    # Shift model and supports upward so their bottom aligns with raft top
    model_offset_z = z_raft_top

    prog.step(40, f"Applied {tilt_angle}° tilt around {tilt_axis} axis")

    # Generate raft geometry
    raft_tris = generate_raft(cfg["raft"], mn, mx, z_raft_top)
    total_raft_h = cfg["raft"]["total_height_mm"]
    prog.step(55, "Raft built (angled \\___/)" if cfg["raft"]["style"]!="simple" else "Raft built (simple)")

    # Generate supports based on current model geometry
    supports_tris, n_sup = generate_supports(tris, mn, mx, z_raft_top, cfg["supports"], verbose=args.verbose)
    prog.step(75, f"Placed {n_sup} supports ({cfg['supports']['density']})")

    # Output path
    out = args.out or os.path.splitext(os.path.basename(args.input_stl))[0] + "_supported.stl"

    # Write STL with separate solids
    write_ascii_stl(out, raft_tris, solid_name="raft")
    append_ascii_stl(out, supports_tris, solid_name="supports")
    append_ascii_stl(out, tris, solid_name="nerds_cluster")
    prog.step(100, f"STL written → {out}")

    if args.verbose:
        print("🔍 Verbose mode enabled — detailed generation log follows")
        print("-------------------------------------------------------")
        print_verbose_config(cfg)

    print_finish(
        out_path=out,
        support_density=cfg["supports"]["density"],
        n_supports=n_sup,
        raft_style=cfg["raft"]["style"],
        raft_h=total_raft_h,
        tilt_level=cfg["tilt"]["level"],
        tilt_axis=tilt_axis,
        tilt_angle=tilt_angle,
        updated_settings=settings_written
    )

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nAborted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(2)

