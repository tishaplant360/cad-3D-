"""
Qwen2-VL-7B-Instruct — end-to-end engineering drawing → CadQuery code.
Takes each engineering drawing PNG, generates CadQuery Python, executes it,
exports STEP + STL, and saves a side-by-side visual comparison.
"""
import sys, os, traceback
import torch
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from PIL import Image

MODEL_ID   = "Qwen/Qwen2-VL-7B-Instruct"
CACHE_DIR  = "/workspace/models/qwen2vl"
DRAWINGS   = sorted(Path("/workspace/inputs/engineering_drawings").glob("*.png"))
VISOUT     = Path("/workspace/visual _output_foreverymodel/qwen2vl")
CODE_OUT   = Path("/workspace/outputs/qwen2vl")
for d in [VISOUT, CODE_OUT, Path(CACHE_DIR)]:
    d.mkdir(parents=True, exist_ok=True)

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

# ── load model ────────────────────────────────────────────────────────────────
print("Loading Qwen2-VL-7B-Instruct …")
from transformers import Qwen2VLForConditionalGeneration, AutoProcessor
from qwen_vl_utils import process_vision_info

model = Qwen2VLForConditionalGeneration.from_pretrained(
    MODEL_ID,
    torch_dtype=torch.bfloat16,
    device_map="auto",
    cache_dir=CACHE_DIR,
)
model.eval()
processor = AutoProcessor.from_pretrained(MODEL_ID, cache_dir=CACHE_DIR)
print("  loaded.")

# ── system prompt ─────────────────────────────────────────────────────────────
SYSTEM = (
    "You are an expert mechanical CAD engineer. "
    "When given an engineering drawing, you produce complete, executable Python "
    "CadQuery code that reconstructs the 3D solid shown. "
    "Rules:\n"
    "- Import cadquery as cq at the top.\n"
    "- End with a variable named `result` holding the final Workplane.\n"
    "- Use only standard CadQuery v2 API (Workplane, box, cylinder, extrude, "
    "cut, union, hole, shell, fillet, chamfer, revolve).\n"
    "- Infer 3D geometry from the 2D view: a circle in a side view is a cylinder, "
    "a step profile is a stepped solid, a flange is an extruded disc with bolt holes.\n"
    "- Output ONLY the Python code block, no explanation."
)

USER_TMPL = (
    "This is a mechanical engineering drawing. "
    "Generate complete CadQuery Python code to reconstruct the 3D solid shown.\n"
    "Clue: {hint}"
)

HINTS = {
    "flange_drawing":         "circular flange plate with central hub hole and 6 bolt holes",
    "hex_nut_drawing":        "hexagonal nut with central threaded hole",
    "l_bracket_drawing":      "L-shaped bracket with two mounting holes",
    "spur_gear_drawing":      "spur gear with teeth around circumference and central bore",
    "stepped_shaft_drawing":  "stepped cylindrical shaft with multiple diameter sections",
    "t_bracket_orthographic": "T-shaped bracket shown in three orthographic views",
}

# ── inference ─────────────────────────────────────────────────────────────────
def infer(img_path: Path) -> str:
    hint = HINTS.get(img_path.stem, "mechanical part")
    messages = [
        {"role": "system", "content": SYSTEM},
        {
            "role": "user",
            "content": [
                {"type": "image", "image": str(img_path)},
                {"type": "text",  "text": USER_TMPL.format(hint=hint)},
            ],
        },
    ]
    text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    image_inputs, video_inputs = process_vision_info(messages)
    inputs = processor(
        text=[text],
        images=image_inputs,
        videos=video_inputs,
        padding=True,
        return_tensors="pt",
    ).to(DEVICE)

    with torch.inference_mode():
        out_ids = model.generate(
            **inputs,
            max_new_tokens=1200,
            do_sample=False,
            repetition_penalty=1.05,
        )
    gen = out_ids[0][inputs["input_ids"].shape[1]:]
    raw = processor.decode(gen, skip_special_tokens=True).strip()

    # extract code block if model wrapped it in ```python ... ```
    if "```" in raw:
        parts = raw.split("```")
        for i, p in enumerate(parts):
            if p.startswith("python"):
                raw = parts[i][6:].strip() if len(parts) > i else raw
                break
            elif i % 2 == 1:          # inside a fence
                raw = p.strip()
                break
    return raw

# ── execute CadQuery code ─────────────────────────────────────────────────────
def exec_cq(code: str):
    ns = {}
    exec(code, ns)
    for name in ("result", "solid", "r", "solid0"):
        if name in ns:
            import cadquery as cq
            obj = ns[name]
            if isinstance(obj, cq.Workplane):
                return obj
    raise RuntimeError("No CadQuery Workplane found in generated code")

# ── run pipeline ──────────────────────────────────────────────────────────────
results = {}

for img_path in DRAWINGS:
    stem = img_path.stem
    print(f"\n{'='*55}\n{stem}")

    try:
        code = infer(img_path)
        results[stem] = {"status": "generated", "code": code}

        # save code
        (CODE_OUT / f"{stem}_qwen2vl.py").write_text(code)
        print(f"  code ({len(code)} chars)")
        print(code[:300])

        # execute
        import cadquery as cq
        solid = exec_cq(code)
        stl_path  = CODE_OUT / f"{stem}_qwen2vl.stl"
        step_path = CODE_OUT / f"{stem}_qwen2vl.step"
        cq.exporters.export(solid, str(stl_path))
        cq.exporters.export(solid, str(step_path))
        results[stem]["status"] = "ok"
        results[stem]["stl"]  = str(stl_path)
        results[stem]["step"] = str(step_path)
        print(f"  ✓ STEP + STL exported")

    except Exception as e:
        results[stem]["status"] = results[stem].get("status", "error")
        results[stem]["error"]  = str(e)
        print(f"  ✗ {e}")
        stl_path = None

    # ── visual ────────────────────────────────────────────────────────────────
    import trimesh

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))

    # col 0: input drawing
    img_arr = np.array(Image.open(img_path).convert("RGB"))
    axes[0].imshow(img_arr)
    axes[0].set_title("Input engineering drawing", fontsize=10, fontweight="bold")
    axes[0].axis("off")

    # col 1: generated code
    code_disp = results[stem].get("code", "(no code)")
    code_disp = code_disp[:900] + ("\n…" if len(code_disp) > 900 else "")
    axes[1].axis("off")
    axes[1].set_facecolor("#f0f4f8")
    axes[1].text(0.02, 0.98, code_disp, transform=axes[1].transAxes,
                 fontsize=5.5, va="top", family="monospace", color="#1e1e2e")
    axes[1].set_title("Qwen2-VL-7B generated CadQuery", fontsize=10, fontweight="bold")

    # col 2: 3D mesh scatter (if execution succeeded)
    stl_file = results[stem].get("stl")
    if stl_file and Path(stl_file).exists():
        try:
            mesh = trimesh.load_mesh(stl_file)
            pts, _ = trimesh.sample.sample_surface(mesh, 3000)
            axes[2].scatter(pts[:, 0] - pts[:, 2]*0.3,
                            pts[:, 1] + pts[:, 2]*0.45,
                            c=pts[:, 2], cmap="coolwarm", s=3, alpha=0.8)
            axes[2].set_aspect("equal")
            v = mesh.vertices
            bb = f"bbox {v[:,0].ptp():.2f} × {v[:,1].ptp():.2f} × {v[:,2].ptp():.2f}"
            axes[2].set_title(f"Reconstructed 3D solid\n{bb}", fontsize=9, fontweight="bold")
        except Exception as e:
            axes[2].text(0.5, 0.5, f"Render error:\n{e}", ha="center",
                         va="center", transform=axes[2].transAxes, fontsize=8)
    else:
        err = results[stem].get("error", "execution failed")
        axes[2].text(0.5, 0.5, f"Execution failed:\n{str(err)[:80]}",
                     ha="center", va="center", transform=axes[2].transAxes,
                     fontsize=8, color="#c0392b")
    axes[2].axis("off")

    status_tag = "✓ OK" if results[stem]["status"] == "ok" else "✗ " + results[stem].get("status","?")
    fig.suptitle(f"Qwen2-VL-7B — {stem}  [{status_tag}]",
                 fontsize=13, fontweight="bold", y=1.01)
    fig.tight_layout()
    out = VISOUT / f"{stem}_vs_output.png"
    fig.savefig(out, dpi=120, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  visual → {out.name}")

# ── summary ───────────────────────────────────────────────────────────────────
ok = sum(1 for v in results.values() if v["status"] == "ok")
print(f"\n\nQwen2-VL: {ok}/{len(results)} full pipeline (image→code→STEP) successful")
for k, v in results.items():
    print(f"  {'✓' if v['status']=='ok' else '✗'} {k}: {v['status']}")
