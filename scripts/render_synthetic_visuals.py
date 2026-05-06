"""
Render final visual comparisons for synthetic 3D CAD-Coder results.
Uses pre-built GT STLs from manifest and fixed predicted STLs.
"""
import json, trimesh
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

MANIFEST  = Path("/workspace/synthetic_3d_cad_coder_test/manifest.json")
FIXED_DIR = Path("/workspace/synthetic_3d_cad_coder_test/cad_coder_test/fixed")
IMG_DIR   = Path("/workspace/synthetic_3d_cad_coder_test/images")
VIS_DIR   = Path("/workspace/synthetic_3d_cad_coder_test/cad_coder_test/fixed_visuals")
VISOUT    = Path("/workspace/visual _output_foreverymodel/cad_coder")

manifest = json.loads(MANIFEST.read_text())

def scatter_stl(stl_path, ax, title, color="plasma"):
    try:
        mesh = trimesh.load_mesh(str(stl_path))
        pts, _ = trimesh.sample.sample_surface(mesh, 2000)
        # isometric-ish projection: x-right, z-up, y-depth
        ax.scatter(pts[:, 0] - pts[:, 2]*0.35,
                   pts[:, 1] + pts[:, 2]*0.5,
                   c=pts[:, 2], cmap=color, s=4, alpha=0.8)
        ax.set_aspect("equal")
        ax.axis("off")
        ax.set_title(title, fontsize=9, fontweight="bold")
    except Exception as e:
        ax.text(0.5, 0.5, f"Render error:\n{str(e)[:40]}", ha="center",
                va="center", fontsize=7, transform=ax.transAxes)
        ax.axis("off")

for entry in manifest:
    shape  = entry["name"]
    gt_stl = Path(entry["gt_stl"])
    img    = IMG_DIR / f"{shape}.png"

    # Collect predicted STLs (attempt1, attempt2)
    pred_stls = sorted(FIXED_DIR.glob(f"{shape}_attempt*_fixed.stl"))

    ncols = 1 + 1 + len(pred_stls)   # img + GT + predictions
    fig, axes = plt.subplots(1, ncols, figsize=(4.5 * ncols, 5.5))
    if ncols == 1:
        axes = [axes]

    # ── input image ────────────────────────────────────────────────────────
    from PIL import Image as PILImage
    import numpy as np
    if img.exists():
        axes[0].imshow(np.array(PILImage.open(img).convert("RGB")))
        axes[0].set_title("Input rendering", fontsize=9, fontweight="bold")
        axes[0].axis("off")
    else:
        axes[0].text(0.5, 0.5, "No image", ha="center", va="center")
        axes[0].axis("off")

    # ── GT STL ──────────────────────────────────────────────────────────────
    scatter_stl(gt_stl, axes[1], "Ground truth STL", color="viridis")

    # ── predictions ─────────────────────────────────────────────────────────
    for i, pred_stl in enumerate(pred_stls):
        attempt_num = i + 1
        scatter_stl(pred_stl, axes[2 + i],
                    f"CAD-Coder\nattempt {attempt_num}", color="plasma")

    desc = entry.get("description", shape)
    fig.suptitle(
        f"CAD-Coder — Synthetic 3D: {shape}\n{desc}",
        fontsize=12, fontweight="bold", y=1.02
    )
    fig.tight_layout()

    out1 = VIS_DIR  / f"{shape}_final.png"
    out2 = VISOUT   / f"synthetic_{shape}_final.png"
    fig.savefig(out1, dpi=130, bbox_inches="tight", facecolor="white")
    fig.savefig(out2, dpi=130, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  {shape} → {out1.name}")

print("\nDone — visuals in:")
print(f"  {VIS_DIR}")
print(f"  {VISOUT}")
