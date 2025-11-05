import json

def print_verbose_config(cfg):
    print("⚙️ Final Configuration:")
    print(json.dumps(cfg, indent=2))

def print_finish(out_path, support_density, n_supports, raft_style, raft_h, tilt_level, tilt_axis, tilt_angle, updated_settings):
    print("\n✅ STL generated:", out_path)
    print(f"   Supports: {support_density} ({n_supports} pillars)")
    print(f"   Raft: {raft_style} ({raft_h:.2f} mm angled)" if raft_style!="simple" else f"   Raft: simple ({raft_h:.2f} mm)")
    print(f"   Tilt: {tilt_level} (~{tilt_angle}° around {tilt_axis})")
    if updated_settings:
        print(f"   Settings saved → {updated_settings}")
    print("-------------------------------------------------------")

