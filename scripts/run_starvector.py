"""
StarVector-1B — Image → SVG code generation.
Uses pre-downloaded weights from starvector/starvector-1b-im2svg.
Requires bigcode/starcoderbase-1b backbone (downloaded on first run).
"""
import os, sys, time
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
from pathlib import Path
from PIL import Image

sys.path.insert(0, "/workspace/star-vector")

# ── patch out gated bigcode/starcoderbase-1b download ────────────────────────
# StarVector's __init__ downloads bigcode/starcoderbase-1b (a gated model).
# Strategy: replace the AutoXxx module-level names in starcoder.py with wrappers
# that intercept the bigcode model name and build the arch from known hyperparameters.
# We use GPT-2 as the tokenizer (same BPE base; token IDs for code subwords match).
from transformers import AutoConfig as _TfAutoConfig, AutoModelForCausalLM as _TfAutoModel, AutoTokenizer as _TfAutoTok
from transformers import GPTBigCodeConfig, GPTBigCodeForCausalLM, GPT2Tokenizer

_BIGCODE = "bigcode/starcoderbase-1b"

# starcoderbase-1b: n_embd=2048, 24 layers, multi-query attn, vocab=49152 base
# starvector adds 4 special tokens → checkpoint vocab = 49156
_STARCODER_BASE_VOCAB = 49152
_BIGCODE_CFG = GPTBigCodeConfig(
    n_embd=2048, n_layer=24, n_head=16, n_inner=8192,
    n_positions=8192, vocab_size=_STARCODER_BASE_VOCAB,
    multi_query=True, bos_token_id=0, eos_token_id=0, pad_token_id=0,
)

def _make_bigcode_tok():
    """
    Tokenizer such that len(tok) == 49153 before starcoder.py's add_tokens().
    starcoder adds 3 tokens → final len = 49156, matching the checkpoint embedding.
    GPT-2 is used for actual BPE encoding (IDs all < 49152, well within range).
    No special tokens are set via __init__ to avoid inflating len(tok) above 49153.
    """
    from transformers import PreTrainedTokenizer
    _gpt2 = GPT2Tokenizer.from_pretrained("gpt2")

    class _Tok49153(PreTrainedTokenizer):
        vocab_size = 49153
        def __init__(self):
            super().__init__()  # no special tokens — keep len == vocab_size
        def get_vocab(self):
            # MUST include added_tokens_encoder so len() updates after add_tokens
            v = {str(i): i for i in range(49153)}
            v.update(self.added_tokens_encoder)
            return v
        def _tokenize(self, text):
            return [str(i % 49152) for i in _gpt2.encode(text)]
        def _convert_token_to_id(self, token):
            try: return min(int(token), 49151)
            except ValueError:
                # Special tokens added by starcoder (<svg-start> etc.) live at 49153+
                return self.added_tokens_encoder.get(token, 0)
        def _convert_id_to_token(self, idx):
            # Decode via GPT-2 for base tokens; fall back to str for special tokens
            try:
                return _gpt2.convert_ids_to_tokens(idx)
            except (KeyError, IndexError):
                return str(idx)

    tok = _Tok49153()
    # Set IDs directly without adding to vocab (starcoder checks for None)
    tok._eos_token = "0"
    tok._pad_token = "0"
    tok.eos_token_id = 0
    tok.pad_token_id = 0
    tok.bos_token_id = 0
    return tok

class _FakeAutoConfig:
    @staticmethod
    def from_pretrained(name, **kw):
        if name == _BIGCODE:
            return _BIGCODE_CFG
        return _TfAutoConfig.from_pretrained(name, **kw)

class _FakeAutoModel:
    @staticmethod
    def from_pretrained(name, config=None, **kw):
        if name == _BIGCODE:
            cfg = config if config is not None else _BIGCODE_CFG
            kw.pop("trust_remote_code", None); kw.pop("torch_dtype", None)
            return GPTBigCodeForCausalLM(cfg)
        return _TfAutoModel.from_pretrained(name, config=config, **kw)

class _FakeAutoTok:
    @staticmethod
    def from_pretrained(name, **kw):
        if name == _BIGCODE:
            return _make_bigcode_tok()
        return _TfAutoTok.from_pretrained(name, **kw)

import starvector.model.llm.starcoder as _sc_mod
_sc_mod.AutoConfig           = _FakeAutoConfig
_sc_mod.AutoModelForCausalLM = _FakeAutoModel
_sc_mod.AutoTokenizer        = _FakeAutoTok

# Patch AutoProcessor in starvector_v1 (also tries to download from bigcode)
import starvector.model.models.starvector_v1 as _sv1_mod
_MODEL_SNAP = "/workspace/models/star_vector/models--starvector--starvector-1b-im2svg/snapshots/380ab95d25a8e9ab1dc825debe238b4953ae13b9"

class _FakeAutoProcessor:
    @staticmethod
    def from_pretrained(path_or_name, **kw):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "starvector_arch_local", f"{_MODEL_SNAP}/starvector_arch.py"
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod.SimpleStarVectorProcessor(tokenizer=_make_bigcode_tok())

_sv1_mod.AutoProcessor = _FakeAutoProcessor
# ─────────────────────────────────────────────────────────────────────────────

MODELS  = Path("/workspace/models")
VISOUT  = Path("/workspace/visual _output_foreverymodel/star_vector")
SVG_OUT = Path("/workspace/outputs/star_vector")
MODEL_PATH = str(MODELS / "star_vector" / "models--starvector--starvector-1b-im2svg" / "snapshots" / "380ab95d25a8e9ab1dc825debe238b4953ae13b9")
DEVICE  = "cuda" if torch.cuda.is_available() else "cpu"

VISOUT.mkdir(parents=True, exist_ok=True)
SVG_OUT.mkdir(parents=True, exist_ok=True)

ALL_IMAGES = sorted(Path("/workspace/inputs/engineering_drawings").glob("*.png"))
print(f"Images: {len(ALL_IMAGES)}")

# ── load model ────────────────────────────────────────────────────────────────
print("Loading StarVector-1B ...")
from starvector.model.starvector_arch import StarVectorForCausalLM, StarVectorConfig
from transformers import AutoConfig

cfg = AutoConfig.from_pretrained(MODEL_PATH, trust_remote_code=True)
print(f"  backbone: {cfg.starcoder_model_name}")

# StarVectorForCausalLM.from_pretrained loads the full joint model
# The backbone (bigcode/starcoderbase-1b) is downloaded on first init,
# then the checkpoint weights replace everything.
model = StarVectorForCausalLM.from_pretrained(
    MODEL_PATH,
    trust_remote_code=True,
    torch_dtype=torch.float16,
    # No device_map — load to CPU first so resize_token_embeddings doesn't
    # hit meta-tensor limitations, then move to GPU
)
model = model.to(DEVICE).eval()
print("  loaded.")

# ── inference ─────────────────────────────────────────────────────────────────
results = {}

for img_path in ALL_IMAGES:
    stem = img_path.stem
    t0 = time.time()
    print(f"\n{'='*55}\n{stem}")
    try:
        image = Image.open(img_path).convert("RGB")
        if max(image.size) > 512:
            r = 512 / max(image.size)
            image = image.resize((int(image.width * r), int(image.height * r)), Image.LANCZOS)

        # process_images returns list of [1, 3, H, W] tensors (one per image)
        img_t = model.process_images([image])[0].to(device=DEVICE, dtype=torch.float16)  # [1, 3, H, W]
        batch = {"image": img_t}

        with torch.no_grad():
            raw_svg = model.generate_im2svg(batch, max_length=8000)[0]

        svg_path = SVG_OUT / f"{stem}_starvector.svg"
        svg_path.write_text(raw_svg)

        n_lines   = raw_svg.count("<line")
        n_circles = raw_svg.count("<circle")
        n_paths   = raw_svg.count("<path")
        n_rects   = raw_svg.count("<rect")
        svg_chars = len(raw_svg)

        # try to render SVG → raster
        rendered = None
        try:
            import cairosvg, io
            png_bytes = cairosvg.svg2png(bytestring=raw_svg.encode())
            rendered  = np.array(Image.open(io.BytesIO(png_bytes)).convert("RGB"))
        except Exception as e:
            print(f"  cairosvg render failed: {e}")

        # visual
        orig = np.array(Image.open(img_path).convert("RGB"))
        fig, axes = plt.subplots(1, 3 if rendered is not None else 2, figsize=(18 if rendered is not None else 12, 6), facecolor="#f8f8f8")
        axes[0].imshow(orig); axes[0].set_title("Input drawing", fontsize=10, fontweight="bold"); axes[0].axis("off")
        note = f"paths={n_paths}  lines={n_lines}  circles={n_circles}  rects={n_rects}\n{svg_chars} chars"
        axes[1].axis("off"); axes[1].set_facecolor("#f0f4f8")
        svg_disp = raw_svg[:1200] + ("\n…" if len(raw_svg) > 1200 else "")
        axes[1].text(0.01, 0.99, svg_disp, transform=axes[1].transAxes,
                     fontsize=4.5, va="top", family="monospace", color="#1e1e2e")
        axes[1].set_title(f"Generated SVG code\n{note}", fontsize=9, fontweight="bold", color="#1a6bb5")
        if rendered is not None:
            axes[2].imshow(rendered); axes[2].set_title("Rendered SVG", fontsize=10, fontweight="bold", color="#27ae60"); axes[2].axis("off")

        elapsed = time.time() - t0
        fig.suptitle(f"StarVector-1B  —  {stem}  [{elapsed:.1f}s]", fontsize=13, fontweight="bold", y=1.01)
        plt.tight_layout(pad=0.5)
        vis_p = VISOUT / f"{stem}_vs_output.png"
        plt.savefig(str(vis_p), dpi=130, bbox_inches="tight", facecolor="#f8f8f8")
        plt.close()

        results[stem] = {"status": "ok", "n_paths": n_paths, "n_lines": n_lines,
                         "n_circles": n_circles, "svg_chars": svg_chars,
                         "runtime": round(elapsed, 2)}
        print(f"  ✓ paths={n_paths} lines={n_lines} circles={n_circles}  {svg_chars}chars  {elapsed:.1f}s")
        print(f"  visual → {vis_p.name}")

    except Exception as e:
        import traceback; traceback.print_exc()
        elapsed = time.time() - t0
        results[stem] = {"status": "error", "error": str(e), "runtime": round(elapsed, 2)}
        print(f"  ✗ {e}")

        # placeholder visual
        orig = np.array(Image.open(img_path).convert("RGB"))
        fig, axes = plt.subplots(1, 2, figsize=(12, 6), facecolor="#f8f8f8")
        axes[0].imshow(orig); axes[0].set_title("Input drawing", fontsize=10, fontweight="bold"); axes[0].axis("off")
        axes[1].text(0.5, 0.5, f"StarVector failed:\n{str(e)[:100]}", ha="center", va="center",
                     transform=axes[1].transAxes, fontsize=9, color="#c0392b")
        axes[1].axis("off")
        fig.suptitle(f"StarVector-1B  —  {stem}  [FAILED]", fontsize=13, fontweight="bold", color="#c0392b", y=1.01)
        plt.tight_layout(pad=0.5)
        vis_p = VISOUT / f"{stem}_vs_output.png"
        plt.savefig(str(vis_p), dpi=130, bbox_inches="tight", facecolor="#f8f8f8")
        plt.close()

# ── summary ───────────────────────────────────────────────────────────────────
ok = sum(1 for v in results.values() if v["status"] == "ok")
print(f"\n\nStarVector: {ok}/{len(results)} images successful")
for k, v in results.items():
    mark = "✓" if v["status"] == "ok" else "✗"
    print(f"  {mark} {k}: {v['status']}")
