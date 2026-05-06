"""
Fix truncated CAD-Coder output for synthetic 3D data.

Problems in every raw file:
  1. First line (after import) is a mid-expression suffix of the
     wp_sketch0 = cq.Workplane(cq.Plane(...)) definition — the beginning was cut.
  2. Last line may also be truncated (mid-expression).

Strategy:
  - Detect the truncated first expression line.
  - Find the first *complete* wp_sketchN (N>0) definition, copy its xDir + normal.
  - Reconstruct sketch0 with origin (0,0,0) and same orientation.
  - Drop any trailing partial/incomplete lines.
  - Execute the repaired code with CadQuery and export STL + STEP.
  - Render side-by-side: input image | GT mesh | predicted mesh.
"""

import re, sys, traceback, json
import cadquery as cq
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

RAW_DIR   = Path("/workspace/synthetic_3d_cad_coder_test/cad_coder_test/raw")
GT_DIR    = Path("/workspace/synthetic_3d_cad_coder_test/gt")
IMG_DIR   = Path("/workspace/synthetic_3d_cad_coder_test/images")
OUT_DIR   = Path("/workspace/synthetic_3d_cad_coder_test/cad_coder_test/fixed")
VIS_DIR   = Path("/workspace/synthetic_3d_cad_coder_test/cad_coder_test/fixed_visuals")
VISOUT    = Path("/workspace/visual _output_foreverymodel/cad_coder")

for d in [OUT_DIR, VIS_DIR, VISOUT]:
    d.mkdir(parents=True, exist_ok=True)

# ─── helpers ──────────────────────────────────────────────────────────────────

def is_complete_line(line: str) -> bool:
    """True when a line forms a syntactically valid Python statement."""
    try:
        compile(line.strip(), "<test>", "exec")
        return True
    except SyntaxError:
        return False

def count_paren_balance(s: str) -> int:
    return s.count("(") - s.count(")")

def find_first_complete_workplane(lines: list[str]) -> str | None:
    """Return the first complete wp_sketchN = cq.Workplane(...) line (N > 0)."""
    for line in lines:
        m = re.match(r"wp_sketch[1-9]\d*\s*=\s*cq\.Workplane\(", line)
        if m and count_paren_balance(line) == 0:
            return line.strip()
    return None

def extract_vectors(workplane_line: str):
    """Extract all cq.Vector(x,y,z) tuples from a workplane line."""
    vecs = re.findall(r"cq\.Vector\(([^)]+)\)", workplane_line)
    parsed = []
    for v in vecs:
        try:
            coords = tuple(float(x.strip()) for x in v.split(","))
            parsed.append(coords)
        except ValueError:
            pass
    return parsed  # [origin, xDir, normal]

def build_sketch0_line(xdir, normal):
    """Reconstruct sketch0 Workplane at origin (0,0,0) with same orientation."""
    def fmtvec(v):
        return "cq.Vector({}, {}, {})".format(*v)
    origin = (0.0, 0.0, 0.0)
    return (
        f"wp_sketch0 = cq.Workplane(cq.Plane("
        f"{fmtvec(origin)}, {fmtvec(xdir)}, {fmtvec(normal)}))"
    )

def repair_code(raw_text: str) -> str:
    lines = raw_text.splitlines()

    # ── strip leading import (may or may not be present) ──────────────────────
    start = 0
    if lines and lines[0].strip().startswith("import cadquery"):
        start = 1

    body = lines[start:]

    # ── identify truncated first line ─────────────────────────────────────────
    # A valid first statement would start with 'wp_', 'loop', 'solid', '#', etc.
    valid_starts = ("wp_", "loop", "solid", "#", "r =", "r=", "import")
    first_is_truncated = bool(body) and not any(
        body[0].lstrip().startswith(p) for p in valid_starts
    )

    # ── reconstruct sketch0 line ──────────────────────────────────────────────
    ref_line = find_first_complete_workplane(body)
    if first_is_truncated:
        if ref_line:
            vecs = extract_vectors(ref_line)
            if len(vecs) >= 3:
                xdir, normal = vecs[1], vecs[2]
            elif len(vecs) == 2:
                xdir, normal = vecs[0], vecs[1]
            else:
                # Fallback: standard XY plane
                xdir, normal = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
        else:
            xdir, normal = (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)
        body[0] = build_sketch0_line(xdir, normal)

    # ── drop trailing incomplete lines ────────────────────────────────────────
    while body:
        last = body[-1].strip()
        if not last or last.startswith("#"):
            body.pop()
            continue
        if count_paren_balance(last) != 0:
            body.pop()  # truncated tail
        else:
            break

    return "import cadquery as cq\n" + "\n".join(body)

def exec_cq(code: str):
    """Execute CadQuery code; return the solid object or raise."""
    ns = {}
    exec(code, ns)
    # Try 'solid', then 'solid0', then 'r', then last Workplane
    for name in ("solid", "solid0", "r"):
        if name in ns:
            obj = ns[name]
            if isinstance(obj, cq.Workplane):
                return obj
    raise RuntimeError("No solid found after exec")

def render_stl_as_scatter(stl_path: Path, ax, title: str):
    """Render an STL as a scatter plot of surface sample points."""
    import trimesh
    mesh = trimesh.load_mesh(str(stl_path))
    pts, _ = trimesh.sample.sample_surface(mesh, 2000)
    ax.scatter(pts[:, 0], pts[:, 2], c=pts[:, 1], cmap="plasma", s=3, alpha=0.7)
    ax.set_title(title, fontsize=8)
    ax.set_aspect("equal")
    ax.axis("off")

# ─── process every (shape, attempt) pair ──────────────────────────────────────

# Group files by shape name
raw_files = sorted(RAW_DIR.glob("*.py"))
shapes = {}
for f in raw_files:
    m = re.match(r"(.+)_attempt(\d+)\.py", f.name)
    if m:
        shape, attempt = m.group(1), int(m.group(2))
        shapes.setdefault(shape, {})[attempt] = f

all_results = {}

for shape, attempts in sorted(shapes.items()):
    print(f"\n{'='*60}")
    print(f"Shape: {shape}")
    shape_results = {}

    for attempt, raw_path in sorted(attempts.items()):
        tag = f"{shape}_attempt{attempt}"
        raw_text = raw_path.read_text()

        # ── repair ────────────────────────────────────────────────────────────
        try:
            fixed_code = repair_code(raw_text)
        except Exception as e:
            print(f"  attempt{attempt}: repair error: {e}")
            shape_results[attempt] = {"status": "repair_error", "error": str(e)}
            continue

        fixed_path = OUT_DIR / f"{tag}_fixed.py"
        fixed_path.write_text(fixed_code)

        # ── execute ───────────────────────────────────────────────────────────
        try:
            solid = exec_cq(fixed_code)
            stl_path = OUT_DIR / f"{tag}_fixed.stl"
            step_path = OUT_DIR / f"{tag}_fixed.step"
            cq.exporters.export(solid, str(stl_path))
            cq.exporters.export(solid, str(step_path))
            shape_results[attempt] = {"status": "ok", "stl": str(stl_path)}
            print(f"  attempt{attempt}: ✓  exported STL + STEP")
        except Exception as e:
            shape_results[attempt] = {"status": "exec_error", "error": str(e)}
            print(f"  attempt{attempt}: exec error: {e}")
            stl_path = None

    all_results[shape] = shape_results

    # ── visual comparison (one figure per shape) ──────────────────────────────
    # Columns: input image | GT | attempt1 | attempt2
    img_candidates = list(IMG_DIR.glob(f"{shape}*")) if IMG_DIR.exists() else []
    gt_candidates  = list(GT_DIR.glob(f"{shape}*"))

    ok_attempts = [(a, r) for a, r in shape_results.items() if r["status"] == "ok"]
    ncols = 1 + (1 if gt_candidates else 0) + len(ok_attempts)
    fig, axes = plt.subplots(1, ncols, figsize=(4 * ncols, 5))
    if ncols == 1:
        axes = [axes]

    col = 0
    # input image
    if img_candidates:
        from PIL import Image as PILImage
        img = np.array(PILImage.open(img_candidates[0]).convert("RGB"))
        axes[col].imshow(img)
        axes[col].set_title("Input image", fontsize=8)
        axes[col].axis("off")
    else:
        axes[col].text(0.5, 0.5, "No input image", ha="center", va="center", fontsize=8)
        axes[col].axis("off")
    col += 1

    # GT mesh (execute GT script)
    if gt_candidates:
        try:
            gt_code = gt_candidates[0].read_text()
            gt_ns = {}
            exec(gt_code, gt_ns)
            gt_solid = None
            for name in ("result", "solid", "r"):
                if name in gt_ns and isinstance(gt_ns[name], cq.Workplane):
                    gt_solid = gt_ns[name]
                    break
            if gt_solid:
                gt_stl = OUT_DIR / f"{shape}_gt.stl"
                cq.exporters.export(gt_solid, str(gt_stl))
                render_stl_as_scatter(gt_stl, axes[col], "Ground truth")
        except Exception as e:
            axes[col].text(0.5, 0.5, f"GT error:\n{str(e)[:50]}", ha="center",
                           va="center", fontsize=7, wrap=True)
            axes[col].axis("off")
        col += 1

    # predicted attempts
    for attempt, res in ok_attempts:
        render_stl_as_scatter(Path(res["stl"]), axes[col],
                              f"CAD-Coder attempt {attempt}")
        col += 1

    fig.suptitle(f"CAD-Coder 3D Synthetic — {shape}", fontsize=11, fontweight="bold")
    fig.tight_layout()

    vis_path  = VIS_DIR / f"{shape}_comparison.png"
    vis_path2 = VISOUT  / f"synthetic_{shape}_vs_output.png"
    fig.savefig(vis_path,  dpi=110, bbox_inches="tight", facecolor="white")
    fig.savefig(vis_path2, dpi=110, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  visual → {vis_path.name}")

# ─── summary ──────────────────────────────────────────────────────────────────
print("\n\n" + "="*60)
print("SUMMARY")
total_ok = 0
for shape, res in all_results.items():
    for att, r in res.items():
        mark = "✓" if r["status"] == "ok" else "✗"
        total_ok += r["status"] == "ok"
        print(f"  {mark} {shape} attempt{att}: {r['status']}")

summary_path = OUT_DIR / "fix_summary.json"
summary_path.write_text(json.dumps(all_results, indent=2))
print(f"\n{total_ok} / {sum(len(v) for v in all_results.values())} executions successful")
print(f"Summary → {summary_path}")
