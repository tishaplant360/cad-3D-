"""Run CAD-Coder (LLaVA-LLaMA-13B) on all 6 engineering drawings."""
import sys, os
sys.path.insert(0, "/workspace/repos/CAD-Coder")

import torch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
from PIL import Image

# ── paths ────────────────────────────────────────────────────────────────────
MODEL_PATH = "/workspace/models/cad_coder/models--CADCODER--CAD-Coder/snapshots/ff60c11d60e839c1da2c4fe445129df7dd89773e"
DRAWINGS   = sorted(Path("/workspace/inputs/engineering_drawings").glob("*.png"))
VISOUT     = Path("/workspace/visual _output_foreverymodel/cad_coder")
VISOUT.mkdir(parents=True, exist_ok=True)
CODE_OUT   = Path("/workspace/outputs/cad_coder")
CODE_OUT.mkdir(parents=True, exist_ok=True)
DEVICE     = "cuda" if torch.cuda.is_available() else "cpu"

# ── load model ───────────────────────────────────────────────────────────────
from llava.model.builder   import load_pretrained_model
from llava.mm_utils        import tokenizer_image_token, get_model_name_from_path
from llava.constants       import IMAGE_TOKEN_INDEX, DEFAULT_IMAGE_TOKEN
from llava.conversation    import conv_templates, SeparatorStyle

print("Loading CAD-Coder …")
model_name = "cad-coder"  # must contain 'cad' for image-processor branch in builder.py
tokenizer, model, image_processor, context_len = load_pretrained_model(
    model_path  = MODEL_PATH,
    model_base  = None,
    model_name  = model_name,
    load_8bit   = False,
    load_4bit   = False,
    device_map  = "auto",
)
model.eval()
print(f"  model: {model_name}  |  device: {next(model.parameters()).device}  |  dtype: {next(model.parameters()).dtype}")
print(f"  image_processor: {type(image_processor)}")

# ── prompt ────────────────────────────────────────────────────────────────────
PROMPT = (
    "You are a mechanical CAD expert. "
    "Generate complete, executable Python CadQuery code that reconstructs the 3D solid "
    "shown in this engineering drawing. "
    "Use cq.Workplane and standard CadQuery primitives. "
    "Output only the code, no explanations."
)

def infer_cad_coder(img_path: Path) -> str:
    """Run one image through CAD-Coder; return the raw generated string."""
    img = Image.open(img_path).convert("RGB")
    image_tensor = image_processor.preprocess(img, return_tensors="pt")["pixel_values"]
    image_tensor = image_tensor.half().to(DEVICE)

    conv = conv_templates["llava_v1"].copy()
    inp  = DEFAULT_IMAGE_TOKEN + "\n" + PROMPT
    conv.append_message(conv.roles[0], inp)
    conv.append_message(conv.roles[1], None)
    prompt_text = conv.get_prompt()

    input_ids = tokenizer_image_token(
        prompt_text, tokenizer, IMAGE_TOKEN_INDEX, return_tensors="pt"
    ).unsqueeze(0).to(DEVICE)

    with torch.inference_mode():
        out_ids = model.generate(
            input_ids,
            images          = image_tensor,
            do_sample       = False,
            max_new_tokens  = 1024,
            use_cache       = True,
        )

    # decode only the newly generated part
    gen_ids = out_ids[0][input_ids.shape[1]:]
    return tokenizer.decode(gen_ids, skip_special_tokens=True).strip()

# ── run on every drawing ──────────────────────────────────────────────────────
results = {}
for img_path in DRAWINGS:
    stem = img_path.stem
    print(f"\n=== {stem} ===")
    try:
        code = infer_cad_coder(img_path)
        results[stem] = {"status": "ok", "code": code}

        # save code
        code_file = CODE_OUT / f"{stem}_cadcoder.py"
        code_file.write_text(code)
        print(f"  code ({len(code)} chars)  → {code_file}")
        print(code[:250])

        # ── visual comparison ────────────────────────────────────────────────
        img_arr = np.array(Image.open(img_path).convert("RGB"))

        fig, axes = plt.subplots(1, 2, figsize=(16, 7))

        # left: input drawing
        axes[0].imshow(img_arr)
        axes[0].set_title("Input engineering drawing", fontsize=10, fontweight="bold")
        axes[0].axis("off")

        # right: generated CadQuery code
        axes[1].axis("off")
        display_code = code[:1200] if len(code) > 1200 else code
        axes[1].text(
            0.02, 0.98, display_code,
            transform   = axes[1].transAxes,
            fontsize    = 6.5,
            va          = "top",
            family      = "monospace",
            color       = "#1a1a2e",
            wrap        = True,
        )
        axes[1].set_facecolor("#f8f9fa")
        axes[1].set_title("Generated CadQuery code  (CAD-Coder)", fontsize=10, fontweight="bold")

        fig.suptitle(
            f"CAD-Coder — {stem}",
            fontsize=13, fontweight="bold", y=1.01, color="#2d3436"
        )
        fig.tight_layout()
        out_path = VISOUT / f"{stem}_vs_output.png"
        fig.savefig(out_path, dpi=120, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        print(f"  visual → {out_path}")

    except Exception as e:
        import traceback
        results[stem] = {"status": "error", "error": str(e)}
        print(f"  ERROR: {e}")
        traceback.print_exc()

# ── summary ───────────────────────────────────────────────────────────────────
ok = sum(1 for v in results.values() if v["status"] == "ok")
print(f"\n\nCAD-Coder: {ok}/{len(results)} successful")
for k, v in results.items():
    mark = "✓" if v["status"] == "ok" else "✗"
    print(f"  {mark} {k}: {v['status']}")
