"""
HAWP v2 — Holistically-Attracted Wireframe Parsing on all image types.
Runs on engineering drawings, scanned variants, and mechanical blueprints.
Exports DXF + visual comparison per image.
"""
import os, sys, time
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from pathlib import Path
from PIL import Image
import ezdxf

REPOS    = Path("/workspace/repos")
MODELS   = Path("/workspace/models")
VISOUT   = Path("/workspace/visual _output_foreverymodel/hawp")
DXF_OUT  = Path("/workspace/outputs/hawp")
CKPT     = MODELS / "hawp_checkpoints" / "hawpv2-edb9b23f.pth"
DEVICE   = "cuda" if torch.cuda.is_available() else "cpu"

VISOUT.mkdir(parents=True, exist_ok=True)
DXF_OUT.mkdir(parents=True, exist_ok=True)

# Gather all images
ALL_IMAGES = (
    sorted(Path("/workspace/inputs/engineering_drawings").glob("*.png")) +
    sorted(Path("/workspace/inputs/scanned").glob("*.png")) +
    sorted(Path("/workspace/inputs/mechanical_blueprints").glob("*.png"))
)
print(f"Total images: {len(ALL_IMAGES)}")

# ── load HAWP ─────────────────────────────────────────────────────────────────
sys.path.insert(0, str(REPOS / "hawp"))
import yaml, easydict
from hawp.fsl.model import build_model as hawp_build

cfg_path = REPOS / "hawp" / "configs" / "hawpv2.yaml"
with open(cfg_path) as f:
    hawp_cfg = easydict.EasyDict(yaml.safe_load(f))

print("Building HAWP model ...")
hawp_model = hawp_build(hawp_cfg).to(DEVICE)
state = torch.load(str(CKPT), map_location=DEVICE, weights_only=False)
sd = state.get("model", state)
sd = {k.replace("module.", ""): v for k, v in sd.items()}
missing, unexpected = hawp_model.load_state_dict(sd, strict=False)
print(f"  missing={len(missing)}  unexpected={len(unexpected)}")
hawp_model.eval()
print("  loaded.")

# ── helpers ───────────────────────────────────────────────────────────────────
def save_dxf(lines, path):
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    for x1, y1, x2, y2 in lines:
        msp.add_line((x1, y1), (x2, y2))
    doc.saveas(str(path))

TARGET_SIZE = 512  # HAWP expects 512×512

def infer(img_path: Path):
    img_bgr = cv2.imread(str(img_path))
    if img_bgr is None:
        return None
    img_rgb  = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    orig_h, orig_w = img_rgb.shape[:2]
    # resize to model's expected 512×512
    img_rgb_resized = cv2.resize(img_rgb, (TARGET_SIZE, TARGET_SIZE), interpolation=cv2.INTER_LINEAR)
    h, w = TARGET_SIZE, TARGET_SIZE

    mean = np.array([0.485, 0.456, 0.406])
    std  = np.array([0.229, 0.224, 0.225])
    img_n = (img_rgb_resized / 255.0 - mean) / std
    img_t = torch.tensor(img_n, dtype=torch.float32).permute(2, 0, 1).unsqueeze(0).to(DEVICE)

    annotations = [{"width": w, "height": h, "filename": str(img_path)}]
    with torch.no_grad():
        out, _ = hawp_model(img_t, annotations=annotations)

    lines_raw  = out.get("lines_pred")
    scores_raw = out.get("lines_score")

    lines = []
    if lines_raw is not None:
        lp = lines_raw.cpu().numpy()   # shape (N,4) already in pixel coords
        sc = scores_raw.cpu().numpy() if scores_raw is not None else np.ones(len(lp))
        for l, s in zip(lp, sc):
            if s < 0.05:
                continue
            x1, y1, x2, y2 = l[:4]
            lines.append([float(x1), float(y1), float(x2), float(y2), float(s)])

    # colour-coded confidence overlay (on resized image)
    vis = img_rgb_resized.copy()
    cmap = plt.cm.RdYlGn
    for l in lines:
        x1, y1, x2, y2, s = int(l[0]), int(l[1]), int(l[2]), int(l[3]), l[4]
        col = tuple(int(c * 255) for c in cmap(s)[:3])
        cv2.line(vis, (x1, y1), (x2, y2), col, 2)

    return lines, vis, img_rgb, orig_h, orig_w

# ── run ───────────────────────────────────────────────────────────────────────
results = {}
for img_path in ALL_IMAGES:
    stem = img_path.stem
    t0 = time.time()
    try:
        res = infer(img_path)
        if res is None:
            print(f"  {stem}: could not read image")
            continue
        lines, vis_rgb, orig_rgb, orig_h, orig_w = res

        # save DXF
        dxf_p = DXF_OUT / f"{stem}_hawp.dxf"
        save_dxf([[l[0], l[1], l[2], l[3]] for l in lines], dxf_p)

        # save visual
        fig, axes = plt.subplots(1, 2, figsize=(14, 6), facecolor="#f8f8f8")
        axes[0].imshow(orig_rgb)  # show original resolution
        axes[0].set_title("Input", fontsize=10, fontweight="bold"); axes[0].axis("off")
        axes[1].imshow(vis_rgb)
        mean_conf = np.mean([l[4] for l in lines]) if lines else 0.0
        axes[1].set_title(
            f"HAWP v2 — {len(lines)} lines detected\nmean conf={mean_conf:.3f}",
            fontsize=10, fontweight="bold", color="#1a6bb5"
        )
        axes[1].axis("off")
        fig.suptitle(f"HAWP v2  —  {stem}", fontsize=13, fontweight="bold", y=1.01)
        plt.tight_layout(pad=0.5)
        vis_p = VISOUT / f"{stem}_vs_output.png"
        plt.savefig(str(vis_p), dpi=130, bbox_inches="tight", facecolor="#f8f8f8")
        plt.close()

        elapsed = time.time() - t0
        results[stem] = {"status": "ok", "lines": len(lines), "mean_conf": round(mean_conf, 4), "runtime": round(elapsed, 2)}
        print(f"  {stem:45s}  lines={len(lines):4d}  conf={mean_conf:.3f}  {elapsed:.2f}s")

    except Exception as e:
        import traceback; traceback.print_exc()
        results[stem] = {"status": "error", "error": str(e)}
        print(f"  {stem}: ERROR {e}")

# ── summary ───────────────────────────────────────────────────────────────────
print(f"\n\nHAWP summary: {sum(1 for v in results.values() if v['status']=='ok')}/{len(results)} images OK")
for k, v in results.items():
    if v["status"] == "ok":
        print(f"  ✓ {k}: {v['lines']} lines, conf={v['mean_conf']}")
    else:
        print(f"  ✗ {k}: {v.get('error', '?')[:60]}")
