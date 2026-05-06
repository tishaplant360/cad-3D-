"""Run CAD-Recode v1.5 on all point clouds in /workspace/data/*.npz."""
import sys
sys.path.insert(0, "/workspace/scripts")

import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from transformers import AutoTokenizer

from cad_recode_model import CADRecode

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
DATA_DIR = Path("/workspace/data")
VISOUT = Path("/workspace/visual _output_foreverymodel/cad_recode")
VISOUT.mkdir(parents=True, exist_ok=True)
MODEL_CACHE = "/workspace/models/cad_recode"
N_PTS = 256

# ── helpers ─────────────────────────────────────────────────────────────────

def fps_sample(pts: np.ndarray, n: int) -> np.ndarray:
    idx = [0]
    dists = np.full(len(pts), np.inf)
    for _ in range(n - 1):
        d = np.linalg.norm(pts - pts[idx[-1]], axis=1)
        dists = np.minimum(dists, d)
        idx.append(int(np.argmax(dists)))
    return pts[idx]


def load_cloud(path: Path) -> np.ndarray:
    d = np.load(path)
    pts = d["points"].astype(np.float32)
    lo, hi = pts.min(0), pts.max(0)
    span = (hi - lo).max()
    pts = (pts - (lo + hi) / 2) / (span + 1e-8)
    if len(pts) > N_PTS:
        pts = fps_sample(pts, N_PTS)
    elif len(pts) < N_PTS:
        idx = np.random.choice(len(pts), N_PTS - len(pts))
        pts = np.vstack([pts, pts[idx]])
    return pts


def render_cloud(pts: np.ndarray, title: str, ax):
    ax.scatter(pts[:, 0], pts[:, 2], c=pts[:, 1], cmap="viridis", s=4)
    ax.set_title(title, fontsize=8)
    ax.set_aspect("equal")
    ax.axis("off")


# ── load model ───────────────────────────────────────────────────────────────

print("Loading tokenizer …")
tok = AutoTokenizer.from_pretrained(
    "Qwen/Qwen2-1.5B",
    cache_dir=MODEL_CACHE,
    pad_token="<|im_end|>",
    padding_side="left",
)

print("Loading model …")
try:
    import flash_attn  # noqa: F401
    attn_impl = "flash_attention_2"
except ImportError:
    attn_impl = "eager"
model = CADRecode.from_pretrained(
    "filapro/cad-recode-v1.5",
    cache_dir=MODEL_CACHE,
    torch_dtype="auto",
    attn_implementation=attn_impl,
).eval().to(DEVICE)
print(f"Model on {DEVICE}, dtype={next(model.parameters()).dtype}")

# ── inference ────────────────────────────────────────────────────────────────

IM_START_ID = tok("<|im_start|>")["input_ids"][0]

def infer(pts: np.ndarray) -> str:
    # Build input: N_PTS pad tokens + 1 <|im_start|> token
    input_ids = [tok.pad_token_id] * len(pts) + [IM_START_ID]
    attention_mask = [-1] * len(pts) + [1]

    ids_t = torch.tensor(input_ids).unsqueeze(0).to(DEVICE)
    mask_t = torch.tensor(attention_mask, dtype=torch.long).unsqueeze(0).to(DEVICE)
    pc_t = torch.tensor(pts, dtype=torch.float32).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        out = model.generate(
            input_ids=ids_t,
            attention_mask=mask_t,
            point_cloud=pc_t,
            max_new_tokens=512,
            pad_token_id=tok.pad_token_id,
        )

    # Decode only the newly generated tokens (skip input prefix)
    gen_ids = out[0][ids_t.shape[1]:]
    return tok.decode(gen_ids, skip_special_tokens=True).strip()


# ── run on all clouds ─────────────────────────────────────────────────────────

npz_files = sorted(DATA_DIR.glob("*.npz"))
results = {}

for npz_path in npz_files:
    stem = npz_path.stem
    print(f"\n=== {stem} ===")
    try:
        pts = load_cloud(npz_path)
        code = infer(pts)
        results[stem] = {"status": "ok", "code": code}
        print(code[:300])

        fig, axes = plt.subplots(1, 2, figsize=(14, 6))
        render_cloud(pts, f"Input cloud\n{stem}", axes[0])
        axes[1].axis("off")
        axes[1].text(
            0.02, 0.98, code if code else "(empty output)",
            transform=axes[1].transAxes,
            fontsize=6, va="top", family="monospace",
        )
        axes[1].set_title("Generated CadQuery code", fontsize=9)
        fig.suptitle(f"CAD-Recode v1.5 — {stem}", fontsize=11, fontweight="bold")
        out_path = VISOUT / f"{stem}_vs_output.png"
        fig.savefig(out_path, dpi=100, bbox_inches="tight")
        plt.close(fig)
        print(f"  saved → {out_path}")

    except Exception as e:
        import traceback
        results[stem] = {"status": "error", "error": str(e)}
        print(f"  ERROR: {e}")
        traceback.print_exc()

ok = sum(1 for v in results.values() if v["status"] == "ok")
print(f"\n\nCAD-Recode: {ok}/{len(results)} successful")
