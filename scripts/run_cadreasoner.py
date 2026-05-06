"""
CADReasoner — Mesh-visual refinement of CAD-Coder synthetic outputs.
Takes GT STL + CAD-Coder predicted STL + predicted Python code,
renders a side-by-side mesh view via PyVista, and feeds it to
Qwen2-VL to generate refined CadQuery code.
"""
import os, sys, time, json, traceback
os.environ["DISPLAY"] = ":99"  # Xvfb virtual display
os.environ["PYVISTA_OFF_SCREEN"] = "true"

import numpy as np
import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path("/workspace/repos/CADReasoner")))

CHECKPOINT = "kulibinai/cadreasoner"
CACHE_DIR  = "/workspace/models/cadreasoner"
FIXED_DIR  = Path("/workspace/synthetic_3d_cad_coder_test/cad_coder_test/fixed")
MANIFEST   = Path("/workspace/synthetic_3d_cad_coder_test/manifest.json")
VISOUT     = Path("/workspace/visual _output_foreverymodel/cadreasoner")
CODE_OUT   = Path("/workspace/outputs/cadreasoner")
DEVICE     = "cuda" if torch.cuda.is_available() else "cpu"

VISOUT.mkdir(parents=True, exist_ok=True)
CODE_OUT.mkdir(parents=True, exist_ok=True)

manifest = json.loads(MANIFEST.read_text())

# ── load CADReasoner ──────────────────────────────────────────────────────────
print("Loading CADReasoner (Qwen2-VL) ...")
from transformers import AutoConfig, AutoProcessor, Qwen2VLForConditionalGeneration
from transformers import Qwen2Config
from qwen_vl_utils import process_vision_info

def init_model(checkpoint):
    processor = AutoProcessor.from_pretrained(
        checkpoint,
        resized_width=14 * 17 * 2,
        resized_height=14 * 17 * 4,
        padding_side="left",
        trust_remote_code=True,
        use_fast=True,
        cache_dir=CACHE_DIR,
    )
    config = AutoConfig.from_pretrained(checkpoint, trust_remote_code=True, cache_dir=CACHE_DIR)
    if isinstance(getattr(config, "text_config", None), dict):
        tc = dict(config.text_config); tc.pop("model_type", None)
        config.text_config = Qwen2Config(**tc)
    model = Qwen2VLForConditionalGeneration.from_pretrained(
        checkpoint,
        config=config,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        trust_remote_code=True,
        cache_dir=CACHE_DIR,
    )
    model.eval()
    return model, processor

model, processor = init_model(CHECKPOINT)
print("  loaded.")

# ── PyVista mesh rendering ────────────────────────────────────────────────────
import pyvista as pv

def render_mesh_pil(gt_stl: str, pred_stl: str = None) -> Image.Image:
    """Render GT (green channel) and optional pred (red channel) as PIL Image."""
    img_size = 14 * 17 * 2  # match CADReasoner training resolution
    pl = pv.Plotter(off_screen=True, window_size=(img_size, img_size * 2))

    gt_mesh = pv.read(gt_stl)
    pl.add_mesh(gt_mesh, color="green", opacity=0.6)

    if pred_stl and Path(pred_stl).exists():
        pred_mesh = pv.read(pred_stl)
        pl.add_mesh(pred_mesh, color="red", opacity=0.4)

    pl.view_isometric()
    pl.camera.zoom(0.85)
    arr = pl.screenshot(None, return_img=True)
    pl.close()
    return Image.fromarray(arr).convert("RGB")

# ── system prompt ─────────────────────────────────────────────────────────────
SYSTEM = (
    "You are an expert mechanical CAD engineer. "
    "You will see a 3D mesh visualization where green shows the ground-truth shape "
    "and red shows the current model prediction. "
    "Generate complete, executable CadQuery Python code that accurately reconstructs "
    "the green (ground truth) shape. "
    "Rules: import cadquery as cq. End with `result` holding the final Workplane. "
    "Output ONLY the Python code block."
)

def build_messages(render_img: Image.Image, pred_code: str, shape_desc: str) -> list:
    code_preview = pred_code[:600] + ("\n# [truncated]" if len(pred_code) > 600 else "")
    user_text = (
        f"Shape: {shape_desc}\n\n"
        f"Current predicted code (may be wrong):\n```python\n{code_preview}\n```\n\n"
        "Correct the code to match the ground truth (green mesh) shown in the image."
    )
    return [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": [
                {"type": "image", "image": render_img},
                {"type": "text",  "text": user_text},
            ],
        },
    ]

def infer(render_img: Image.Image, pred_code: str, shape_desc: str) -> str:
    messages = build_messages(render_img, pred_code, shape_desc)
    text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    image_inputs, video_inputs = process_vision_info(messages)
    inputs = processor(
        text=[text], images=image_inputs, videos=video_inputs,
        padding=True, return_tensors="pt",
    ).to(DEVICE)

    with torch.inference_mode():
        out_ids = model.generate(
            **inputs,
            max_new_tokens=800,
            do_sample=False,
            repetition_penalty=1.05,
        )
    gen = out_ids[0][inputs["input_ids"].shape[1]:]
    raw = processor.decode(gen, skip_special_tokens=True).strip()

    # strip code fence if present
    if "```" in raw:
        parts = raw.split("```")
        for i, p in enumerate(parts):
            if p.startswith("python"):
                raw = parts[i][6:].strip()
                break
            elif i % 2 == 1:
                raw = p.strip()
                break
    return raw

# ── execute CadQuery ──────────────────────────────────────────────────────────
import cadquery as cq

def exec_cq(code: str):
    ns = {}
    exec(code, ns)
    for name in ("result", "solid", "r", "solid0"):
        if name in ns and isinstance(ns[name], cq.Workplane):
            return ns[name]
    raise RuntimeError("No CadQuery Workplane found in generated code")

# ── run pipeline ──────────────────────────────────────────────────────────────
results = {}

for entry in manifest:
    shape     = entry["name"]
    gt_stl    = entry["gt_stl"]
    shape_desc = entry.get("description", shape)

    print(f"\n{'='*60}\n{shape}: {shape_desc}")

    # find CAD-Coder predicted files for this shape
    pred_stls = sorted(FIXED_DIR.glob(f"{shape}_attempt*_fixed.stl"))
    pred_pys  = sorted(FIXED_DIR.glob(f"{shape}_attempt*_fixed.py"))
    if not pred_stls:
        print(f"  No predicted STL for {shape}, using GT-only render")
        pred_stl_path = None
        pred_code = "import cadquery as cq\n# No predicted code available\nresult = None\n"
    else:
        pred_stl_path = str(pred_stls[0])  # use attempt1
        pred_code = pred_pys[0].read_text() if pred_pys else "import cadquery as cq\n"

    try:
        # render mesh view
        render_img = render_mesh_pil(gt_stl, pred_stl_path)
        print(f"  rendered mesh view: {render_img.size}")

        # infer refined code
        refined_code = infer(render_img, pred_code, shape_desc)
        results[shape] = {"status": "generated", "code": refined_code}
        print(f"  code generated: {len(refined_code)} chars")
        print(refined_code[:300])

        # save code
        code_path = CODE_OUT / f"{shape}_cadreasoner.py"
        code_path.write_text(refined_code)

        # execute
        try:
            solid = exec_cq(refined_code)
            stl_p  = CODE_OUT / f"{shape}_cadreasoner.stl"
            step_p = CODE_OUT / f"{shape}_cadreasoner.step"
            cq.exporters.export(solid, str(stl_p))
            cq.exporters.export(solid, str(step_p))
            results[shape]["status"] = "ok"
            results[shape]["stl"]  = str(stl_p)
            results[shape]["step"] = str(step_p)
            print(f"  ✓ STL + STEP exported")
        except Exception as e:
            print(f"  exec failed: {e}")
            results[shape]["exec_error"] = str(e)
            stl_p = None

    except Exception as e:
        traceback.print_exc()
        results[shape] = {"status": "error", "error": str(e)}
        print(f"  ✗ {e}")
        render_img = None
        stl_p = None

    # ── visual comparison ────────────────────────────────────────────────────
    import trimesh

    ncols = 4  # input render | gt scatter | pred scatter | refined scatter
    fig, axes = plt.subplots(1, ncols, figsize=(ncols * 5, 5.5), facecolor="#f8f8f8")

    # col 0: mesh render image used as input
    if render_img is not None:
        axes[0].imshow(np.array(render_img))
        axes[0].set_title("Input to CADReasoner\n(GT green / Pred red)", fontsize=9, fontweight="bold")
    else:
        axes[0].text(0.5, 0.5, "Render failed", ha="center", va="center",
                     transform=axes[0].transAxes, fontsize=9)
    axes[0].axis("off")

    def scatter_stl(path, ax, title, cmap="plasma"):
        try:
            mesh = trimesh.load_mesh(str(path))
            pts, _ = trimesh.sample.sample_surface(mesh, 2000)
            ax.scatter(pts[:, 0] - pts[:, 2] * 0.35,
                       pts[:, 1] + pts[:, 2] * 0.5,
                       c=pts[:, 2], cmap=cmap, s=4, alpha=0.8)
            ax.set_aspect("equal")
            ax.set_title(title, fontsize=9, fontweight="bold")
        except Exception as e:
            ax.text(0.5, 0.5, f"Render err:\n{str(e)[:40]}", ha="center", va="center",
                    transform=ax.transAxes, fontsize=7)
        ax.axis("off")

    # col 1: GT
    scatter_stl(gt_stl, axes[1], "Ground truth", cmap="viridis")

    # col 2: CAD-Coder predicted
    if pred_stl_path:
        scatter_stl(pred_stl_path, axes[2], "CAD-Coder (input)", cmap="copper")
    else:
        axes[2].text(0.5, 0.5, "No pred STL", ha="center", va="center",
                     transform=axes[2].transAxes, fontsize=9); axes[2].axis("off")

    # col 3: CADReasoner refined
    r_stl = results.get(shape, {}).get("stl")
    if r_stl and Path(r_stl).exists():
        scatter_stl(r_stl, axes[3], "CADReasoner refined", cmap="plasma")
    else:
        err = results.get(shape, {}).get("exec_error", results.get(shape, {}).get("error", "failed"))
        axes[3].text(0.5, 0.5, f"Exec failed:\n{str(err)[:60]}", ha="center", va="center",
                     transform=axes[3].transAxes, fontsize=8, color="#c0392b")
        axes[3].axis("off")

    status = results.get(shape, {}).get("status", "?")
    fig.suptitle(f"CADReasoner  —  {shape}  [{status}]",
                 fontsize=13, fontweight="bold", y=1.01)
    plt.tight_layout(pad=0.5)
    vis_p = VISOUT / f"{shape}_vs_output.png"
    plt.savefig(str(vis_p), dpi=130, bbox_inches="tight", facecolor="#f8f8f8")
    plt.close()
    print(f"  visual → {vis_p.name}")

# ── summary ───────────────────────────────────────────────────────────────────
ok = sum(1 for v in results.values() if v.get("status") == "ok")
print(f"\n\nCADReasoner: {ok}/{len(results)} shapes fully successful")
for k, v in results.items():
    mark = "✓" if v.get("status") == "ok" else "✗"
    print(f"  {mark} {k}: {v.get('status', '?')}")
