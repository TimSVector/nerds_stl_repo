import argparse, os, sys
from argparse import SUPPRESS
import trimesh  # for geometry repair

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
    p.add_argument("--support", choices=["light", "medium", "dense", "heavy"], default="medium",
                   help="Support density (default: medium)")
    p.add_argument("--raft", choices=["simple", "thin", "medium", "thick"], default="medium",
                   help="Raft style and thickness (default: medium)")
    p.add_argument("--tilt", choices=["none", "low", "medium", "high"], default="medium",
                   help="Tilt level along the long axis (default: medium)")
    p.add_argument("--verbose", action="store_true", help="Verbose output (debug + pretty JSON).")
    # Hidden power-user flag for printer presets
    p.add_argument("--settings", default=None, help=SUPPRESS)
    return p


def main():
    args = build_argparser().parse_args()
    prog = Progress(verbose=args.verbose)

    # ------------------------------------------------------------
    # 1️⃣ Resolve fuzzy + preset config
    cfg, settings_written = resolve_config(
        args.settings, args.support, args.raft, args.tilt, verbose=args.verbose
    )
    prog.step(10, "Configuration loaded")

    # ------------------------------------------------------------
    # 2️⃣ Load STL geometry and repair if needed
    input_path = args.input_stl
    if args.verbose:
        print(f"[DEBUG] Loading STL: {input_path}")
    tris = read_ascii_stl_triangles(input_path)
    mn, mx = bbox(tris)

    # Optional manifold repair via trimesh
    try:
        mesh = trimesh.load_mesh(input_path)
        if not mesh.is_watertight:
            print("🔧 Repairing non-manifold geometry (filling holes)...")
            mesh = mesh.fill_holes()
            mesh.remove_unreferenced_vertices()
            mesh.merge_vertices()
            # Export back to triangles
            tris = [mesh.triangles[i] for i in range(len(mesh.triangles))]
            mn, mx = bbox(tris)
    except Exception as e:
        if args.verbose:
            print(f"[WARN] trimesh repair skipped: {e}")

    prog.step(20, "Model triangles parsed and validated")

    # ------------------------------------------------------------
    # 3️⃣ Apply tilt along long axis (fuzzy)
    tris, tilt_axis, tilt_angle = apply_tilt_fuzzy(tris, cfg["tilt"], verbose=args.verbose)
    mn, mx = bbox(tris)
    prog.step(40, f"Applied {tilt_angle}° tilt around {tilt_axis} axis")

    # ------------------------------------------------------------
    # 4️⃣ Position correction: lift model above build plate
    total_raft_height = cfg["raft"]["total_height_mm"]
    model_offset_z = total_raft_height
    if args.verbose:
        print(f"[DEBUG] Offsetting model upward by {model_offset_z:.2f} mm to sit above raft")

    tris = translate(tris, (0, 0, model_offset_z))
    mn, mx = bbox(tris)
    z_raft_top = total_raft_height  # raft sits flush on Z=0, model starts above raft top

    # ------------------------------------------------------------
    # 5️⃣ Generate raft geometry
    raft_tris = generate_raft(cfg["raft"], mn, mx, z_raft_top)
    prog.step(55, "Raft built (angled \\____/)" if cfg["raft"]["style"] != "simple" else "Raft built (simple)")

    # ------------------------------------------------------------
    # 5.5️⃣  Sanity printout for raft/support Z placement
    raft_bottom_z = 0.0
    raft_top_z = z_raft_top
    model_bottom_z = raft_top_z
    support_start_z = raft_top_z

    print("🧭  Z-stack sanity check:")
    print(f"   Raft base at Z = {raft_bottom_z:.2f} mm (touching build plate)")
    print(f"   Raft top  at Z = {raft_top_z:.2f} mm (support anchors)")
    print(f"   Model base at Z = {model_bottom_z:.2f} mm (starts here)")
    print(f"   Supports connect at ≈ {support_start_z:.2f} mm\n")

    # ------------------------------------------------------------
    # 6️⃣ Generate supports
    supports_tris, n_sup = generate_supports(tris, mn, mx, z_raft_top, cfg["supports"], verbose=args.verbose)
    prog.step(75, f"Placed {n_sup} supports ({cfg['supports']['density']})")

    # ------------------------------------------------------------
    # 7️⃣ Write final STL
    out_path = args.out or os.path.splitext(os.path.basename(args.input_stl))[0] + "_supported.stl"
    write_ascii_stl(out_path, raft_tris, solid_name="raft")
    append_ascii_stl(out_path, supports_tris, solid_name="supports")
    append_ascii_stl(out_path, tris, solid_name="nerds_cluster")
    prog.step(100, f"STL written → {out_path}")

    # ------------------------------------------------------------
    # 8️⃣ Verbose configuration dump
    if args.verbose:
        print("🔍 Verbose mode enabled — detailed generation log follows")
        print("-------------------------------------------------------")
        print_verbose_config(cfg)

    # ------------------------------------------------------------
    # 9️⃣ Final summary
    print_finish(
        out_path=out_path,
        support_density=cfg["supports"]["density"],
        n_supports=n_sup,
        raft_style=cfg["raft"]["style"],
        raft_h=total_raft_height,
        tilt_level=cfg["tilt"]["level"],
        tilt_axis=tilt_axis,
        tilt_angle=tilt_angle,
        updated_settings=settings_written,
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

