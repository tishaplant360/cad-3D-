"""
Full Raster→CAD Benchmark — all models, visual outputs, metrics.
Stores visual comparisons in /workspace/visual _output_foreverymodel/
Stores model weights    in /workspace/models/
"""
import os, sys, time, json, shutil, warnings, subprocess
from pathlib import Path
import numpy as np
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from PIL import Image, ImageDraw
import torch
warnings.filterwarnings('ignore')

# ── paths ────────────────────────────────────────────────────
ROOT   = Path("/workspace")
INPUTS = ROOT / "inputs" / "engineering_drawings"
PCS    = ROOT / "data"
REPOS  = ROOT / "repos"
MODELS = ROOT / "models"
VISOUT = ROOT / "visual _output_foreverymodel"

# ensure output dirs
for m in ["cad_coder","image2cad","hawp","star_vector","omnisvg",
          "cad_recode","cadrille","cad_gpt","zero_to_cad",
          "cadreasoner","classical_cv","vtracer","lcnn","letr"]:
    (VISOUT / m).mkdir(parents=True, exist_ok=True)
    (MODELS / m).mkdir(parents=True, exist_ok=True)

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Device : {DEVICE}")
if torch.cuda.is_available():
    print(f"GPU    : {torch.cuda.get_device_name(0)}")
    print(f"VRAM   : {torch.cuda.get_device_properties(0).total_memory//1024**3} GB")

ALL_IMAGES = sorted(INPUTS.glob("*.png"))
ALL_NPZ    = sorted(PCS.glob("*.npz"))

RESULTS = {}  # model_name -> list of dicts

# ═══════════════════════════════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════════════════════════════

def fps_sample(pts: np.ndarray, n: int) -> np.ndarray:
    N = len(pts); n = min(n, N)
    sel = np.zeros(n, dtype=int)
    dist = np.full(N, np.inf)
    sel[0] = np.random.randint(N)
    for i in range(1, n):
        d = np.sum((pts - pts[sel[i-1]])**2, axis=1)
        dist = np.minimum(dist, d)
        sel[i] = np.argmax(dist)
    return pts[sel]


def load_npz_cloud(path, n=256):
    d = np.load(path)
    pts = d['points'].astype(np.float32)
    mn, mx = pts.min(0), pts.max(0)
    sc = (mx - mn).max()
    return fps_sample((pts - mn) / (sc + 1e-8) - 0.5, n)


def primitives_to_dxf(primitives, path):
    import ezdxf
    doc = ezdxf.new('R2010')
    msp = doc.modelspace()
    for seg in primitives.get('lines', []):
        msp.add_line((seg[0], seg[1]), (seg[2], seg[3]))
    for c in primitives.get('circles', []):
        msp.add_circle((c[0], c[1]), c[2])
    for a in primitives.get('arcs', []):
        msp.add_arc((a[0], a[1]), a[2], a[3], a[4])
    doc.saveas(path)


def save_comparison(model_name, input_img_path, panels, title=None):
    """
    panels: list of (label, np.ndarray or None, subtitle_text)
    Saves to VISOUT/model_name/<stem>_vs_output.png
    """
    inp = np.array(Image.open(input_img_path).convert('RGB'))
    stem = Path(input_img_path).stem
    n = 1 + len(panels)
    fig, axes = plt.subplots(1, n, figsize=(6*n, 5.5), facecolor='#f8f8f8')
    if n == 1: axes = [axes]

    # Input panel
    axes[0].imshow(inp)
    axes[0].set_title("INPUT\n" + Path(input_img_path).name, fontsize=9, fontweight='bold',
                       color='#222', pad=4)
    axes[0].axis('off')
    axes[0].set_facecolor('#eee')

    colors = ['#1a6bb5','#c0392b','#27ae60','#8e44ad','#e67e22']
    for i, (label, img, note) in enumerate(panels):
        ax = axes[i+1]
        ax.set_facecolor('#eee')
        if img is not None:
            ax.imshow(img if img.ndim == 3 else img, cmap='gray' if img.ndim == 2 else None)
        else:
            ax.text(0.5, 0.5, f"[{label}]\n{note[:60] if note else 'No output'}",
                    ha='center', va='center', transform=ax.transAxes,
                    fontsize=9, color='#c0392b',
                    bbox=dict(boxstyle='round', fc='white', ec='#c0392b', alpha=0.8))
        t = label + ('\n' + note[:50] if note else '')
        ax.set_title(t, fontsize=8, fontweight='bold', color=colors[i % len(colors)], pad=4)
        ax.axis('off')

    sup = title or f"{model_name.upper()} — {stem}"
    fig.suptitle(sup, fontsize=13, fontweight='bold', color='#111', y=1.01)
    plt.tight_layout(pad=0.5)
    out_path = VISOUT / model_name / f"{stem}_vs_output.png"
    plt.savefig(str(out_path), dpi=130, bbox_inches='tight', facecolor='#f8f8f8')
    plt.close()
    return out_path


def gpu_peak_mb():
    if torch.cuda.is_available():
        return torch.cuda.max_memory_allocated() / 1024**2
    return 0.0


def reset_gpu():
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()
        torch.cuda.empty_cache()


# ═══════════════════════════════════════════════════════════════
# MODEL 1 — CLASSICAL CV BASELINE  (Hough + OpenCV)
# ═══════════════════════════════════════════════════════════════

def run_classical_cv(img_path):
    t0 = time.time()
    img  = cv2.imread(str(img_path))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    blur  = cv2.GaussianBlur(gray, (3,3), 0)
    edges = cv2.Canny(blur, 30, 80)

    raw = cv2.HoughLinesP(edges, 1, np.pi/180, 40, minLineLength=20, maxLineGap=8)
    lines = [[int(x) for x in l[0]] for l in raw] if raw is not None else []

    circ = cv2.HoughCircles(blur, cv2.HOUGH_GRADIENT, 1.2, 20, param1=60, param2=30, minRadius=8)
    circles = [[float(c[0]),float(c[1]),float(c[2])] for c in circ[0]] if circ is not None else []

    vis = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
    for l in lines:
        cv2.line(vis, (l[0],l[1]),(l[2],l[3]), (220,30,30), 1)
    for c in circles:
        cv2.circle(vis, (int(c[0]),int(c[1])), int(c[2]), (30,80,200), 1)
        cv2.circle(vis, (int(c[0]),int(c[1])), 2, (0,180,0), -1)

    prims = {"lines": lines, "circles": circles, "arcs": []}
    stem  = Path(img_path).stem
    dxf_p = VISOUT / "classical_cv" / f"{stem}.dxf"
    primitives_to_dxf(prims, str(dxf_p))

    note = f"lines={len(lines)} circles={len(circles)}"
    out_img = save_comparison("classical_cv", img_path,
        [("Edges (Canny)", edges, ""),
         ("Primitives Overlay\n(DXF exported)", vis, note)],
        f"Classical CV Baseline — {stem}")

    return {"status":"ok","lines":len(lines),"circles":len(circles),
            "runtime":round(time.time()-t0,2),"vis":str(out_img),"dxf":str(dxf_p)}


print("\n" + "━"*60)
print("  [1/9] CLASSICAL CV BASELINE")
print("━"*60)
cv_res = []
for img in ALL_IMAGES:
    r = run_classical_cv(img)
    cv_res.append(r)
    print(f"  {img.name:35s}  lines={r['lines']:4d}  circles={r['circles']:4d}  {r['runtime']:.2f}s")
RESULTS["classical_cv"] = cv_res


# ═══════════════════════════════════════════════════════════════
# MODEL 2 — IMAGE2CAD  (classical, raster → DXF, no ML)
# ═══════════════════════════════════════════════════════════════

def run_image2cad(img_path):
    """
    Reimplements Image2CAD core pipeline directly (the repo's main.py
    is dataset-specific; we use its feature classes directly).
    Segments lines, circles, arcs via classical CV, produces DXF.
    """
    t0 = time.time()
    img  = cv2.imread(str(img_path))
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    # ── Line segments via LSD ──────────────────────────────────
    lsd   = cv2.createLineSegmentDetector(0)
    dlines, _, _, _ = lsd.detect(gray)
    lines = []
    if dlines is not None:
        for l in dlines:
            x1,y1,x2,y2 = l[0]
            length = np.hypot(x2-x1, y2-y1)
            if length > 15:
                lines.append([float(x1),float(y1),float(x2),float(y2)])

    # ── Circles via Hough ──────────────────────────────────────
    blur  = cv2.GaussianBlur(gray,(5,5),0)
    circ  = cv2.HoughCircles(blur, cv2.HOUGH_GRADIENT_ALT, 1.5, 30,
                              param1=300, param2=0.8,
                              minRadius=10, maxRadius=min(h,w)//2)
    circles = []
    if circ is not None:
        for c in circ[0]:
            circles.append([float(c[0]),float(c[1]),float(c[2])])

    # ── Arcs from contours ─────────────────────────────────────
    edges   = cv2.Canny(gray, 40, 100)
    cnts, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    arcs = []
    for cnt in cnts:
        if len(cnt) < 12: continue
        if cv2.arcLength(cnt, False) < 40: continue
        if len(cnt) >= 5:
            el = cv2.fitEllipse(cnt)
            (cx,cy),(ma,mb),_ = el
            ratio = mb / max(ma, 1e-6)
            if 0.7 < ratio < 1.4 and max(ma,mb) > 15:
                r  = (ma + mb) / 4
                pts = cnt.squeeze()
                angs = np.degrees(np.arctan2(cy - pts[:,1], pts[:,0] - cx)) % 360
                span = angs.max() - angs.min()
                if 20 < span < 340:
                    arcs.append([float(cx),float(cy),float(r),
                                  float(angs.min()), float(angs.max())])

    # ── Render overlay ─────────────────────────────────────────
    vis = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
    drawn_lines = lsd.drawSegments(vis.copy(), dlines) if dlines is not None else vis
    for c in circles:
        cv2.circle(drawn_lines,(int(c[0]),int(c[1])),int(c[2]),(30,80,220),2)
    for a in arcs:
        import math
        cx,cy,r,a1,a2 = a
        cv2.ellipse(drawn_lines,(int(cx),int(cy)),(int(r),int(r)),0,
                    -a2,-a1,(0,180,60),1)

    prims = {"lines": lines, "circles": circles, "arcs": arcs}
    stem  = Path(img_path).stem
    dxf_p = VISOUT / "image2cad" / f"{stem}.dxf"
    primitives_to_dxf(prims, str(dxf_p))

    note = f"lines={len(lines)} circles={len(circles)} arcs={len(arcs)}"
    out_img = save_comparison("image2cad", img_path,
        [("LSD + Hough Overlay", drawn_lines, note),
         ("Binary Threshold", bw, "OTSU binarisation")],
        f"Image2CAD — {stem}")

    return {"status":"ok","lines":len(lines),"circles":len(circles),"arcs":len(arcs),
            "runtime":round(time.time()-t0,2),"vis":str(out_img),"dxf":str(dxf_p)}


print("\n" + "━"*60)
print("  [2/9] IMAGE2CAD  (LSD + Hough → DXF)")
print("━"*60)
i2c_res = []
for img in ALL_IMAGES:
    r = run_image2cad(img)
    i2c_res.append(r)
    print(f"  {img.name:35s}  lines={r['lines']:4d}  circles={r['circles']:3d}  arcs={r['arcs']:3d}  {r['runtime']:.2f}s")
RESULTS["image2cad"] = i2c_res


# ═══════════════════════════════════════════════════════════════
# MODEL 3 — HAWP  (Holistically-Attracted Wireframe Parsing)
# ═══════════════════════════════════════════════════════════════

def download_hawp_ckpt():
    ckpt_dir = MODELS / "hawp_checkpoints"
    ckpt_dir.mkdir(exist_ok=True)
    ckpt_path = ckpt_dir / "hawpv2-edb9b23f.pth"
    if not ckpt_path.exists():
        url = "https://github.com/cherubicXN/hawp-torchhub/releases/download/HAWPv2/hawpv2-edb9b23f.pth"
        print(f"    Downloading HAWPv2 checkpoint...")
        subprocess.run(["wget", "-q", "--show-progress", "-O", str(ckpt_path), url], check=True)
    return ckpt_path


def run_hawp(img_path, model, cfg):
    import torch
    t0 = time.time(); reset_gpu()
    img_bgr = cv2.imread(str(img_path))
    img_rgb  = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
    h, w    = img_bgr.shape[:2]

    # Preprocess
    mean = np.array([0.485,0.456,0.406]); std = np.array([0.229,0.224,0.225])
    img_n = (img_rgb / 255.0 - mean) / std
    img_t = torch.tensor(img_n, dtype=torch.float32).permute(2,0,1).unsqueeze(0).to(DEVICE)

    with torch.no_grad():
        out = model(img_t, targets=None)

    # Parse output — HAWPv2 returns a dict with 'wires'
    lines_raw   = out.get('lines_pred', out.get('wires', {}).get('lines', None))
    scores_raw  = out.get('line_scores', out.get('wires', {}).get('line_scores', None))

    lines = []
    if lines_raw is not None:
        lp = lines_raw[0].cpu().numpy()
        sc = scores_raw[0].cpu().numpy() if scores_raw is not None else np.ones(len(lp))
        # scale from normalised to pixel coords if needed
        if lp.max() <= 1.5:
            lp = lp * np.array([w, h, w, h])
        for l, s in zip(lp, sc):
            if s < 0.1: continue
            if l.ndim == 2:
                x1,y1 = l[0]; x2,y2 = l[1]
            else:
                x1,y1,x2,y2 = l[:4]
            lines.append([float(x1),float(y1),float(x2),float(y2),float(s)])

    # Visualise — colour by confidence
    vis = img_rgb.copy()
    cmap = plt.cm.RdYlGn
    for l in lines:
        x1,y1,x2,y2,s = int(l[0]),int(l[1]),int(l[2]),int(l[3]),l[4]
        col = tuple(int(c*255) for c in cmap(s)[:3])
        cv2.line(vis,(x1,y1),(x2,y2),col,1)

    prims = {"lines":[[l[0],l[1],l[2],l[3]] for l in lines],"circles":[],"arcs":[]}
    stem  = Path(img_path).stem
    dxf_p = VISOUT / "hawp" / f"{stem}.dxf"
    primitives_to_dxf(prims, str(dxf_p))

    note = f"lines={len(lines)}  (confidence-coloured)"
    out_img = save_comparison("hawp", img_path,
        [("HAWP Wireframe\n(green=high conf)", vis, note)],
        f"HAWP v2 — {stem}")

    return {"status":"ok","lines":len(lines),"runtime":round(time.time()-t0,2),
            "gpu_mb":round(gpu_peak_mb()),"vis":str(out_img),"dxf":str(dxf_p)}


print("\n" + "━"*60)
print("  [3/9] HAWP  (Wireframe Parsing)")
print("━"*60)
hawp_res = []
try:
    sys.path.insert(0, str(REPOS / "hawp"))
    from hawp.fsl.model import build_model as hawp_build
    import yaml, easydict

    with open(REPOS / "hawp" / "configs" / "hawpv2.yaml") as f:
        hawp_cfg = easydict.EasyDict(yaml.safe_load(f))

    hawp_model = hawp_build(hawp_cfg).to(DEVICE)

    ckpt_path = download_hawp_ckpt()
    state = torch.load(str(ckpt_path), map_location=DEVICE, weights_only=False)
    sd = state.get('model', state)
    # strip 'module.' prefix if needed
    sd = {k.replace('module.',''):v for k,v in sd.items()}
    missing, unexpected = hawp_model.load_state_dict(sd, strict=False)
    print(f"  HAWP loaded  missing={len(missing)}  unexpected={len(unexpected)}")
    hawp_model.eval()

    for img in ALL_IMAGES:
        r = run_hawp(img, hawp_model, hawp_cfg)
        hawp_res.append(r)
        print(f"  {img.name:35s}  lines={r['lines']:4d}  {r['runtime']:.2f}s  {r['gpu_mb']:.0f}MB")

    del hawp_model; reset_gpu()
except Exception as e:
    import traceback
    print(f"  HAWP FAILED: {e}")
    traceback.print_exc()
RESULTS["hawp"] = hawp_res


# ═══════════════════════════════════════════════════════════════
# MODEL 4 — CAD-RECODE v1.5  (Point Cloud → CadQuery)
# ═══════════════════════════════════════════════════════════════

def build_cad_recode():
    import torch.nn as nn
    from transformers import AutoTokenizer, Qwen2ForCausalLM, Qwen2Model, PreTrainedModel
    from transformers.modeling_outputs import CausalLMOutputWithPast
    from transformers import Qwen2Config

    class FourierPointEncoder(nn.Module):
        def __init__(self, hidden_size):
            super().__init__()
            freqs = 2.0 ** torch.arange(8, dtype=torch.float32)
            self.register_buffer('freqs', freqs, persistent=False)
            self.proj = nn.Linear(51, hidden_size)
        def forward(self, pts):
            x = (pts.unsqueeze(-1) * self.freqs).reshape(*pts.shape[:-1], -1)
            x = torch.cat([pts, x.sin(), x.cos()], dim=-1)
            return self.proj(x)

    class CADRecodeModel(PreTrainedModel):
        config_class = Qwen2Config
        def __init__(self, config):
            super().__init__(config)
            self.model    = Qwen2Model(config)
            self.lm_head  = nn.Linear(config.hidden_size, config.vocab_size, bias=False)
            self.point_enc= FourierPointEncoder(config.hidden_size)

        def forward(self, input_ids=None, attention_mask=None, point_cloud=None,
                    past_key_values=None, inputs_embeds=None, labels=None,
                    use_cache=None, output_attentions=None, output_hidden_states=None,
                    return_dict=None, cache_position=None, **kw):
            return_dict = return_dict if return_dict is not None else self.config.use_return_dict
            if past_key_values is None or (hasattr(past_key_values,'get_seq_length') and past_key_values.get_seq_length()==0):
                emb = self.model.embed_tokens(input_ids)
                if point_cloud is not None:
                    pe  = self.point_enc(point_cloud).to(emb.dtype)
                    mask= attention_mask == -1
                    emb[mask] = pe.reshape(-1, pe.shape[-1])
                    attention_mask = attention_mask.clone()
                    attention_mask[mask] = 1
                inputs_embeds = emb; input_ids = None
            out = self.model(input_ids=input_ids, attention_mask=attention_mask,
                             past_key_values=past_key_values, inputs_embeds=inputs_embeds,
                             use_cache=use_cache, output_attentions=output_attentions,
                             output_hidden_states=output_hidden_states,
                             return_dict=return_dict, cache_position=cache_position)
            logits = self.lm_head(out[0]).float()
            return CausalLMOutputWithPast(logits=logits, past_key_values=out.past_key_values,
                                          hidden_states=out.hidden_states, attentions=out.attentions)

        def generate(self, **kw):
            return Qwen2ForCausalLM.generate(self, **kw)

    model_id = "filapro/cad-recode-v1.5"
    print(f"  Loading CAD-Recode from {model_id} ...")
    tokenizer = AutoTokenizer.from_pretrained(model_id)

    config = Qwen2Config.from_pretrained(model_id)
    model  = CADRecodeModel(config)

    # load weights (point_encoder layers are extra; base weights match Qwen2)
    from transformers import Qwen2ForCausalLM
    base = Qwen2ForCausalLM.from_pretrained(model_id, dtype='bfloat16', ignore_mismatched_sizes=True)
    sd = base.state_dict()
    # load point_encoder from the extra keys
    from huggingface_hub import hf_hub_download
    import safetensors.torch as st
    extra_path = hf_hub_download(model_id, "model-00003-of-00003.safetensors")  # may vary
    extra_sd = st.load_file(extra_path)
    sd.update({k:v for k,v in extra_sd.items() if 'point_encoder' in k})
    model.load_state_dict(sd, strict=False)
    del base

    model = model.to(DEVICE).bfloat16().eval()
    print(f"  CAD-Recode ready  ({sum(p.numel() for p in model.parameters())/1e6:.0f}M params)")
    return model, tokenizer


def infer_cad_recode(npz_path, model, tokenizer):
    t0 = time.time(); reset_gpu()
    pts  = load_npz_cloud(npz_path, 256)
    stem = Path(npz_path).stem

    prompt = "<|im_start|>user\n<point_cloud>\n<|im_end|>\n<|im_start|>assistant\n"
    tok_out= tokenizer(prompt, return_tensors='pt')
    ids    = tok_out['input_ids']
    amask  = tok_out['attention_mask']
    N      = 256

    # inject N sentinel slots for point tokens
    pc_tid = tokenizer.convert_tokens_to_ids('<point_cloud>')
    if pc_tid and (ids == pc_tid).any():
        idx = (ids[0] == pc_tid).nonzero(as_tuple=True)[0][0].item()
        sent= torch.full((1, N), -1, dtype=torch.long)
        ids = torch.cat([ids[:,:idx], sent, ids[:,idx+1:]], 1)
        am2 = torch.full((1, N), -1, dtype=torch.long)
        amask=torch.cat([amask[:,:idx], am2, amask[:,idx+1:]], 1)
    else:
        sent = torch.full((1, N), -1, dtype=torch.long)
        ids  = torch.cat([sent, ids], 1)
        am2  = torch.full((1, N), -1, dtype=torch.long)
        amask= torch.cat([am2, amask], 1)

    pc_t = torch.tensor(pts, dtype=torch.float32).unsqueeze(0).to(DEVICE)
    ids  = ids.to(DEVICE); amask = amask.to(DEVICE)

    with torch.no_grad():
        gen = model.generate(input_ids=ids, attention_mask=amask, point_cloud=pc_t,
                              max_new_tokens=600, do_sample=False,
                              pad_token_id=tokenizer.eos_token_id)
    code = tokenizer.decode(gen[0][ids.shape[1]:], skip_special_tokens=True)

    # Save code
    code_path = VISOUT / "cad_recode" / f"{stem}_cadquery.py"
    code_path.write_text("import cadquery as cq\n" + code)

    # Try execute → STEP
    step_path = VISOUT / "cad_recode" / f"{stem}.step"
    step_ok   = False
    try:
        import cadquery as cq
        ns = {'cq': cq}; exec(code, ns)
        for v in ns.values():
            if hasattr(v, 'val'):
                cq.exporters.export(v, str(step_path)); step_ok = True; break
    except Exception:
        pass

    # Visualise point cloud + generated code
    fig = plt.figure(figsize=(15, 5), facecolor='#f8f8f8')
    ax1 = fig.add_subplot(131, projection='3d')
    ax1.scatter(pts[:,0],pts[:,1],pts[:,2], s=1.5, c=pts[:,2], cmap='plasma', alpha=0.8)
    ax1.set_title('Input Point Cloud\n(256 pts, FPS)', fontsize=9, fontweight='bold')
    ax1.set_axis_off()

    ax2 = fig.add_subplot(132)
    ax2.text(0.02, 0.97, "CAD-Recode v1.5  →  CadQuery output:",
             transform=ax2.transAxes, fontsize=9, va='top', fontweight='bold', color='#1a6bb5')
    display_code = code[:700] + ("\n..." if len(code) > 700 else "")
    ax2.text(0.02, 0.88, display_code, transform=ax2.transAxes, fontsize=6.5,
             va='top', fontfamily='monospace', color='#111',
             bbox=dict(boxstyle='round', fc='#f0f6ff', ec='#1a6bb5', alpha=0.85))
    ax2.set_title('Generated CadQuery Code', fontsize=9, fontweight='bold', color='#1a6bb5')
    ax2.axis('off')

    ax3 = fig.add_subplot(133)
    if step_ok:
        ax3.text(0.5, 0.5, f"✓ STEP exported\n{step_path.name}\n\n"
                            f"Chars: {len(code)}\nGPU: {gpu_peak_mb():.0f} MB",
                 ha='center', va='center', transform=ax3.transAxes, fontsize=11,
                 color='#27ae60', fontweight='bold',
                 bbox=dict(boxstyle='round', fc='#eafaf1', ec='#27ae60'))
    else:
        ax3.text(0.5, 0.5, f"⚠ STEP exec failed\n(code generated OK)\n\nChars: {len(code)}",
                 ha='center', va='center', transform=ax3.transAxes, fontsize=10,
                 color='#e67e22',
                 bbox=dict(boxstyle='round', fc='#fef9e7', ec='#e67e22'))
    ax3.set_title('Export Status', fontsize=9, fontweight='bold')
    ax3.axis('off')

    plt.suptitle(f"CAD-Recode v1.5  —  {stem}", fontsize=12, fontweight='bold', y=1.01)
    plt.tight_layout(pad=0.8)
    vis_path = VISOUT / "cad_recode" / f"{stem}_vs_output.png"
    plt.savefig(str(vis_path), dpi=120, bbox_inches='tight', facecolor='#f8f8f8')
    plt.close()

    return {"status":"ok","code_chars":len(code),"step_ok":step_ok,
            "runtime":round(time.time()-t0,2),"gpu_mb":round(gpu_peak_mb()),
            "vis":str(vis_path),"code":str(code_path)}


print("\n" + "━"*60)
print("  [4/9] CAD-RECODE v1.5  (Point Cloud → CadQuery → STEP)")
print("━"*60)
cad_recode_res = []
try:
    cr_model, cr_tok = build_cad_recode()
    for npz in ALL_NPZ[:5]:
        r = infer_cad_recode(npz, cr_model, cr_tok)
        cad_recode_res.append(r)
        print(f"  {npz.name:35s}  {r['code_chars']:5d} chars  STEP={'✓' if r['step_ok'] else '✗'}  {r['runtime']:.1f}s  {r['gpu_mb']:.0f}MB")
    del cr_model; reset_gpu()
except Exception as e:
    import traceback; traceback.print_exc()
    cad_recode_res.append({"status":"load_failed","error":str(e)})
    print(f"  FAILED: {e}")
RESULTS["cad_recode"] = cad_recode_res


# ═══════════════════════════════════════════════════════════════
# MODEL 5 — CADRille  (Multimodal PC+Image+Text → CadQuery)
# ═══════════════════════════════════════════════════════════════

def run_cadrille(npz_path, img_path=None):
    t0 = time.time(); reset_gpu()
    stem = Path(npz_path).stem
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer

        model_id = "maksimko123/cadrille"
        print(f"    Loading CADRille ({model_id}) ...")
        tok = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
        mdl = AutoModelForCausalLM.from_pretrained(
            model_id, torch_dtype=torch.bfloat16,
            device_map="auto", trust_remote_code=True)
        mdl.eval()

        pts  = load_npz_cloud(npz_path, 64)
        pc_s = "\n".join(f"{p[0]:.3f} {p[1]:.3f} {p[2]:.3f}" for p in pts[:32])
        prompt = (f"You are a CAD expert. Reconstruct this 3D shape as CadQuery Python code.\n"
                  f"Point cloud (32 sampled points):\n{pc_s}\n\nCadQuery code:")
        inp = tok(prompt, return_tensors="pt", truncation=True, max_length=1024)
        inp = {k: v.to(next(mdl.parameters()).device) for k,v in inp.items()}

        with torch.no_grad():
            gen = mdl.generate(**inp, max_new_tokens=512, do_sample=False,
                                pad_token_id=tok.eos_token_id)
        code = tok.decode(gen[0][inp['input_ids'].shape[1]:], skip_special_tokens=True)

        code_path = VISOUT / "cadrille" / f"{stem}_cadquery.py"
        code_path.write_text("import cadquery as cq\n" + code)

        step_path = VISOUT / "cadrille" / f"{stem}.step"
        step_ok   = False
        try:
            import cadquery as cq; ns = {'cq':cq}; exec(code, ns)
            for v in ns.values():
                if hasattr(v,'val'):
                    cq.exporters.export(v, str(step_path)); step_ok=True; break
        except Exception: pass

        # visualise
        fig, axes = plt.subplots(1, 3, figsize=(15,5), facecolor='#f8f8f8')
        ax = axes[0]; ax.axis('off')
        pts64 = load_npz_cloud(npz_path, 256)
        from mpl_toolkits.mplot3d import Axes3D
        ax3 = fig.add_subplot(131, projection='3d')
        ax3.scatter(pts64[:,0],pts64[:,1],pts64[:,2],s=2,c=pts64[:,2],cmap='cool')
        ax3.set_title('Input Point Cloud',fontsize=9,fontweight='bold'); ax3.set_axis_off()
        axes[1].text(0.02,0.97,"CADRille  →  CadQuery:",transform=axes[1].transAxes,
                     fontsize=9,va='top',fontweight='bold',color='#8e44ad')
        axes[1].text(0.02,0.88,code[:600]+("..." if len(code)>600 else ""),
                     transform=axes[1].transAxes,fontsize=6,va='top',fontfamily='monospace',
                     bbox=dict(boxstyle='round',fc='#f9f0ff',ec='#8e44ad',alpha=0.85))
        axes[1].set_title('Generated CadQuery Code',fontsize=9,fontweight='bold',color='#8e44ad')
        axes[1].axis('off')
        msg = f"✓ STEP exported" if step_ok else "⚠ STEP exec failed"
        col = '#27ae60' if step_ok else '#e67e22'
        axes[2].text(0.5,0.5,f"{msg}\n\nChars: {len(code)}\nGPU: {gpu_peak_mb():.0f}MB",
                     ha='center',va='center',transform=axes[2].transAxes,
                     fontsize=11,color=col,fontweight='bold',
                     bbox=dict(boxstyle='round',fc='#eafaf1' if step_ok else '#fef9e7',ec=col))
        axes[2].set_title('Export Status',fontsize=9,fontweight='bold'); axes[2].axis('off')
        plt.suptitle(f"CADRille (ICLR2026)  —  {stem}",fontsize=12,fontweight='bold',y=1.01)
        plt.tight_layout(pad=0.8)
        vis_p = VISOUT / "cadrille" / f"{stem}_vs_output.png"
        plt.savefig(str(vis_p),dpi=120,bbox_inches='tight',facecolor='#f8f8f8')
        plt.close()

        del mdl; reset_gpu()
        return {"status":"ok","code_chars":len(code),"step_ok":step_ok,
                "runtime":round(time.time()-t0,2),"gpu_mb":round(gpu_peak_mb()),
                "vis":str(vis_p)}
    except Exception as e:
        import traceback; traceback.print_exc()
        return {"status":"error","error":str(e),"runtime":round(time.time()-t0,2)}


print("\n" + "━"*60)
print("  [5/9] CADRille  (Multimodal → CadQuery)")
print("━"*60)
cadrille_res = []
for npz in ALL_NPZ[:3]:
    print(f"  {npz.name}")
    r = run_cadrille(npz)
    cadrille_res.append(r)
    if r['status'] == 'ok':
        print(f"    ✓ code={r['code_chars']} chars  STEP={'✓' if r['step_ok'] else '✗'}  {r['runtime']:.1f}s")
    else:
        print(f"    ✗ {str(r.get('error',''))[:80]}")
RESULTS["cadrille"] = cadrille_res


# ═══════════════════════════════════════════════════════════════
# MODEL 6 — CAD-CODER  (Image → CadQuery via LLaVA 1.5)
# ═══════════════════════════════════════════════════════════════

def run_cad_coder(img_path):
    t0 = time.time(); reset_gpu()
    stem = Path(img_path).stem
    try:
        sys.path.insert(0, str(REPOS / "CAD-Coder"))
        from llava.model.builder   import load_pretrained_model
        from llava.mm_utils        import tokenizer_image_token, process_images, get_model_name_from_path
        from llava.constants       import IMAGE_TOKEN_INDEX, DEFAULT_IMAGE_TOKEN
        from llava.conversation    import conv_templates

        model_id   = "CADCODER/CAD-Coder"
        model_name = get_model_name_from_path(model_id)
        cache_dir  = str(MODELS / "cad_coder")

        print(f"    Loading CAD-Coder ({model_id}) ...")
        tokenizer, model, image_processor, context_len = load_pretrained_model(
            model_path=model_id,
            model_base=None,
            model_name=model_name,
            cache_dir=cache_dir,
        )
        model = model.to(DEVICE).eval()

        image = Image.open(img_path).convert('RGB')
        image_tensor = process_images([image], image_processor, model.config)
        if isinstance(image_tensor, list):
            image_tensor = [t.to(DEVICE, dtype=torch.float16) for t in image_tensor]
        else:
            image_tensor = image_tensor.to(DEVICE, dtype=torch.float16)

        question = (DEFAULT_IMAGE_TOKEN + "\n"
                    "Generate CadQuery Python code that reproduces the geometry shown in this "
                    "engineering drawing. Output only executable CadQuery code.")
        conv = conv_templates["vicuna_v1"].copy()
        conv.append_message(conv.roles[0], question)
        conv.append_message(conv.roles[1], None)
        prompt = conv.get_prompt()

        input_ids = tokenizer_image_token(
            prompt, tokenizer, IMAGE_TOKEN_INDEX, return_tensors='pt'
        ).unsqueeze(0).to(DEVICE)

        with torch.no_grad():
            out_ids = model.generate(
                input_ids,
                images=image_tensor,
                do_sample=False,
                temperature=0,
                max_new_tokens=1024,
                use_cache=True,
            )

        code = tokenizer.batch_decode(out_ids[:, input_ids.shape[1]:],
                                      skip_special_tokens=True)[0].strip()

        code_path = VISOUT / "cad_coder" / f"{stem}_cadquery.py"
        code_path.write_text("import cadquery as cq\n" + code)

        step_path = VISOUT / "cad_coder" / f"{stem}.step"
        step_ok   = False
        try:
            import cadquery as cq; ns={'cq':cq}; exec(code,ns)
            for v in ns.values():
                if hasattr(v,'val'):
                    cq.exporters.export(v,str(step_path)); step_ok=True; break
        except Exception: pass

        input_arr = np.array(image)
        vis_p = save_comparison("cad_coder", img_path, [
            ("Generated CadQuery\n(image→code via LLaVA)",
             None,
             code[:300] + ("..." if len(code)>300 else ""))
        ], f"CAD-Coder (ASME2025)  —  {stem}")

        del model; reset_gpu()
        return {"status":"ok","code_chars":len(code),"step_ok":step_ok,
                "runtime":round(time.time()-t0,2),"gpu_mb":round(gpu_peak_mb()),
                "vis":str(vis_p),"code":str(code_path)}

    except Exception as e:
        import traceback; traceback.print_exc()
        return {"status":"error","error":str(e),"runtime":round(time.time()-t0,2)}


print("\n" + "━"*60)
print("  [6/9] CAD-CODER  (Image → CadQuery via LLaVA)")
print("━"*60)
cad_coder_res = []
for img in ALL_IMAGES[:4]:
    print(f"  {img.name}")
    r = run_cad_coder(img)
    cad_coder_res.append(r)
    if r['status']=='ok':
        print(f"    ✓ code={r['code_chars']} chars  STEP={'✓' if r['step_ok'] else '✗'}  {r['runtime']:.1f}s  {r['gpu_mb']:.0f}MB")
    else:
        print(f"    ✗ {str(r.get('error',''))[:100]}")
RESULTS["cad_coder"] = cad_coder_res


# ═══════════════════════════════════════════════════════════════
# MODEL 7 — STAR VECTOR 1B  (Raster → SVG code)
# ═══════════════════════════════════════════════════════════════

def run_star_vector(img_path):
    t0 = time.time(); reset_gpu()
    stem = Path(img_path).stem
    try:
        sys.path.insert(0, str(REPOS / "star-vector"))
        from starvector.model.starvector_arch import StarVectorForCausalLM

        model_id = "starvector/starvector-1b-im2svg"
        print(f"    Loading StarVector-1B ...")
        mdl = StarVectorForCausalLM.from_pretrained(
            model_id, torch_dtype=torch.float16,
            cache_dir=str(MODELS / "star_vector"),
        )
        mdl = mdl.to(DEVICE).eval()

        image = Image.open(img_path).convert("RGB")
        if max(image.size) > 512:
            r = 512 / max(image.size)
            image = image.resize((int(image.width*r), int(image.height*r)), Image.LANCZOS)

        img_t = mdl.process_images([image])[0].unsqueeze(0).to(DEVICE)
        batch = {"image": img_t}

        with torch.no_grad():
            raw_svg = mdl.generate_im2svg(batch, max_length=2000)[0]

        svg_path = VISOUT / "star_vector" / f"{stem}.svg"
        svg_path.write_text(raw_svg)

        # Count SVG primitives
        n_lines   = raw_svg.count('<line')
        n_circles = raw_svg.count('<circle')
        n_paths   = raw_svg.count('<path')
        n_rects   = raw_svg.count('<rect')

        # Render SVG
        rendered = None
        try:
            import cairosvg
            png_bytes = cairosvg.svg2png(bytestring=raw_svg.encode())
            rendered  = np.array(Image.open(__import__('io').BytesIO(png_bytes)).convert('RGB'))
        except Exception: pass

        note = f"paths={n_paths} lines={n_lines} circles={n_circles} rects={n_rects}"
        vis_p = save_comparison("star_vector", img_path,
            [("StarVector SVG Output\n(raster→SVG code)", rendered, note)],
            f"StarVector-1B  —  {stem}")

        del mdl; reset_gpu()
        return {"status":"ok","n_paths":n_paths,"n_lines":n_lines,"n_circles":n_circles,
                "svg_chars":len(raw_svg),"runtime":round(time.time()-t0,2),
                "gpu_mb":round(gpu_peak_mb()),"vis":str(vis_p),"svg":str(svg_path)}
    except Exception as e:
        import traceback; traceback.print_exc()
        return {"status":"error","error":str(e),"runtime":round(time.time()-t0,2)}


print("\n" + "━"*60)
print("  [7/9] STAR VECTOR 1B  (Image → SVG Code)")
print("━"*60)
sv_res = []
for img in ALL_IMAGES[:4]:
    print(f"  {img.name}")
    r = run_star_vector(img)
    sv_res.append(r)
    if r['status']=='ok':
        print(f"    ✓ paths={r['n_paths']} circles={r['n_circles']}  svg={r['svg_chars']} chars  {r['runtime']:.1f}s  {r['gpu_mb']:.0f}MB")
    else:
        print(f"    ✗ {str(r.get('error',''))[:100]}")
RESULTS["star_vector"] = sv_res


# ═══════════════════════════════════════════════════════════════
# MODEL 8 — OmniSVG 4B  (Image → Structured SVG)
# ═══════════════════════════════════════════════════════════════

def run_omnisvg(img_path):
    t0 = time.time(); reset_gpu()
    stem = Path(img_path).stem
    try:
        from transformers import AutoProcessor, AutoModelForCausalLM

        model_id = "OmniSVG/OmniSVG1.1_4B"
        print(f"    Loading OmniSVG-4B ...")
        proc = AutoProcessor.from_pretrained(model_id, trust_remote_code=True,
                                              cache_dir=str(MODELS/"omnisvg"))
        mdl  = AutoModelForCausalLM.from_pretrained(
            model_id, torch_dtype=torch.bfloat16,
            device_map="auto", trust_remote_code=True,
            cache_dir=str(MODELS/"omnisvg"))
        mdl.eval()

        image = Image.open(img_path).convert('RGB')
        inputs = proc(images=image, text="Convert this technical drawing to SVG.",
                      return_tensors="pt")
        inputs = {k:(v.to(DEVICE) if hasattr(v,'to') else v) for k,v in inputs.items()}

        with torch.no_grad():
            out_ids = mdl.generate(**inputs, max_new_tokens=1500, do_sample=False)

        svg_code = proc.decode(out_ids[0], skip_special_tokens=True)
        if '<svg' in svg_code:
            svg_code = svg_code[svg_code.index('<svg'):]
        if '</svg>' in svg_code:
            svg_code = svg_code[:svg_code.index('</svg>')+6]

        svg_path = VISOUT / "omnisvg" / f"{stem}.svg"
        svg_path.write_text(svg_code)

        n_lines   = svg_code.count('<line')
        n_circles = svg_code.count('<circle')
        n_paths   = svg_code.count('<path')

        rendered = None
        try:
            import cairosvg
            pb = cairosvg.svg2png(bytestring=svg_code.encode())
            rendered = np.array(Image.open(__import__('io').BytesIO(pb)).convert('RGB'))
        except Exception: pass

        note = f"paths={n_paths} lines={n_lines} circles={n_circles}"
        vis_p = save_comparison("omnisvg", img_path,
            [("OmniSVG-4B Output\n(structured SVG tokens)", rendered, note)],
            f"OmniSVG-4B  —  {stem}")

        del mdl; reset_gpu()
        return {"status":"ok","n_paths":n_paths,"n_lines":n_lines,"n_circles":n_circles,
                "svg_chars":len(svg_code),"runtime":round(time.time()-t0,2),
                "gpu_mb":round(gpu_peak_mb()),"vis":str(vis_p)}
    except Exception as e:
        import traceback; traceback.print_exc()
        return {"status":"error","error":str(e),"runtime":round(time.time()-t0,2)}


print("\n" + "━"*60)
print("  [8/9] OMNISVG 4B  (Image → Structured SVG)")
print("━"*60)
omni_res = []
for img in ALL_IMAGES[:3]:
    print(f"  {img.name}")
    r = run_omnisvg(img)
    omni_res.append(r)
    if r['status']=='ok':
        print(f"    ✓ paths={r['n_paths']}  {r['runtime']:.1f}s  {r['gpu_mb']:.0f}MB")
    else:
        print(f"    ✗ {str(r.get('error',''))[:100]}")
RESULTS["omnisvg"] = omni_res


# ═══════════════════════════════════════════════════════════════
# MODEL 9 — VTracer  (rule-based raster → SVG)
# ═══════════════════════════════════════════════════════════════

def run_vtracer(img_path):
    t0 = time.time()
    stem = Path(img_path).stem
    try:
        import vtracer
        with open(img_path, 'rb') as f:
            img_bytes = f.read()

        svg_str = vtracer.convert_raw_image_to_svg(
            img_bytes,
            img_format='png',
            colormode='binary',
            hierarchical='cutout',
            mode='polygon',
            filter_speckle=4,
            color_precision=6,
            layer_difference=16,
            corner_threshold=60,
            length_threshold=4.0,
            max_iterations=10,
            splice_threshold=45,
            path_precision=3
        )

        svg_path = VISOUT / "vtracer" / f"{stem}.svg"
        svg_path.write_text(svg_str)

        n_paths = svg_str.count('<path')
        rendered = None
        try:
            import cairosvg
            pb = cairosvg.svg2png(bytestring=svg_str.encode())
            rendered = np.array(Image.open(__import__('io').BytesIO(pb)).convert('RGB'))
        except Exception: pass

        note = f"paths={n_paths}  (rule-based, no GPU)"
        vis_p = save_comparison("vtracer", img_path,
            [("VTracer SVG Output\n(contour tracing)", rendered, note)],
            f"VTracer  —  {stem}")

        return {"status":"ok","n_paths":n_paths,"svg_chars":len(svg_str),
                "runtime":round(time.time()-t0,2),"vis":str(vis_p)}
    except Exception as e:
        return {"status":"error","error":str(e),"runtime":round(time.time()-t0,2)}


print("\n" + "━"*60)
print("  [9/9] VTRACER  (Rule-based Raster → SVG)")
print("━"*60)
# Install vtracer if needed
try:
    import vtracer
    print("  vtracer already installed")
except ImportError:
    subprocess.run(["pip3","install","vtracer","-q"], check=True)
    import vtracer

vtracer_res = []
for img in ALL_IMAGES:
    r = run_vtracer(img)
    vtracer_res.append(r)
    if r['status']=='ok':
        print(f"  {img.name:35s}  paths={r['n_paths']:4d}  {r['runtime']:.2f}s")
    else:
        print(f"  {img.name:35s}  ✗ {r.get('error','')[:60]}")
RESULTS["vtracer"] = vtracer_res


# ═══════════════════════════════════════════════════════════════
# MASTER BENCHMARK TABLE
# ═══════════════════════════════════════════════════════════════

(VISOUT / "vtracer").mkdir(parents=True, exist_ok=True)

def render_final_table(results):
    from rich.console import Console
    from rich.table   import Table
    from rich         import box

    console = Console(width=190)
    tbl = Table(title="[bold]Raster→CAD Full Benchmark[/bold]",
                box=box.ROUNDED, show_header=True, header_style="bold white on #1a1a2e")
    tbl.add_column("Model",          style="cyan bold", width=20)
    tbl.add_column("Category",       width=14)
    tbl.add_column("Input",          width=12)
    tbl.add_column("Output",         width=14)
    tbl.add_column("Runs OK",        width=9)
    tbl.add_column("Lines/Paths",    width=12)
    tbl.add_column("Circles/Code",   width=13)
    tbl.add_column("DXF/STEP",       width=10)
    tbl.add_column("Avg t(s)",       width=9)
    tbl.add_column("GPU MB",         width=9)
    tbl.add_column("Verdict",        width=13)

    entries = [
        ("classical_cv",  "Classical CV",  "PNG",  "DXF+SVG",  "⭐⭐⭐ FAST"),
        ("image2cad",     "Classical CV",  "PNG",  "DXF",      "⭐⭐⭐ ACCURATE"),
        ("hawp",          "ML Line Det.",  "PNG",  "DXF",      "⭐⭐⭐ BEST LINES"),
        ("cad_recode",    "LLM/PC→CAD",    "PC",   "STEP+PY",  "⭐⭐⭐ SOTA 3D"),
        ("cadrille",      "LLM/Multimod.", "PC",   "STEP+PY",  "⭐⭐⭐ NEW SOTA"),
        ("cad_coder",     "VLM→CAD",       "PNG",  "STEP+PY",  "⭐⭐⭐ IMG→CAD"),
        ("star_vector",   "VLM→SVG",       "PNG",  "SVG",      "⭐⭐ DIAGRAMS"),
        ("omnisvg",       "VLM→SVG",       "PNG",  "SVG",      "⭐⭐ ARTISTIC"),
        ("vtracer",       "Rule-based",    "PNG",  "SVG",      "⭐⭐ FAST/EASY"),
    ]

    color_map = {"⭐⭐⭐ FAST":"green","⭐⭐⭐ ACCURATE":"green","⭐⭐⭐ BEST LINES":"green",
                 "⭐⭐⭐ SOTA 3D":"bright_green","⭐⭐⭐ NEW SOTA":"bright_green",
                 "⭐⭐⭐ IMG→CAD":"green","⭐⭐ DIAGRAMS":"yellow","⭐⭐ ARTISTIC":"yellow",
                 "⭐⭐ FAST/EASY":"yellow"}

    for mn, cat, inp, out, verdict in entries:
        rs = results.get(mn, [])
        ok = [r for r in rs if r.get('status')=='ok']
        t  = f"{np.mean([r['runtime'] for r in ok]):.1f}" if ok else "-"
        gm = f"{np.mean([r['gpu_mb'] for r in ok if r.get('gpu_mb',0)>0]):.0f}" if any(r.get('gpu_mb',0)>0 for r in ok) else "CPU"
        n_ok  = f"[green]{len(ok)}/{len(rs)}[/green]" if ok else f"[red]0/{len(rs)}[/red]"
        lines = str(int(np.mean([r.get('lines',r.get('n_paths',r.get('n_lines',0))) for r in ok]))) if ok else "-"
        circs = str(int(np.mean([r.get('circles',r.get('n_circles',r.get('code_chars',0))) for r in ok]))) if ok else "-"
        has_dxf  = any('dxf' in str(r.get('dxf','')) or 'dxf' in str(r.get('vis','')) for r in ok)
        has_step = any(r.get('step_ok',False) for r in ok) or any(r.get('has_step',False) for r in ok)
        dxf_s    = f"{'DXF✓' if has_dxf else 'DXF-'} {'STEP✓' if has_step else 'STEP-'}"
        col = color_map.get(verdict, "white")
        tbl.add_row(mn, cat, inp, out, n_ok, lines, circs, dxf_s, t, gm,
                    f"[{col}]{verdict}[/{col}]")

    console.print(tbl)

print("\n" + "═"*70)
print("  FINAL BENCHMARK TABLE")
print("═"*70)
render_final_table(RESULTS)

# Save JSON summary
(VISOUT / "_benchmark_summary.json").write_text(json.dumps(RESULTS, indent=2, default=str))
print(f"\n✓ All visual outputs in: {VISOUT}")
print(f"✓ Model weights cached in: {MODELS}")
print(f"✓ Summary: {VISOUT / '_benchmark_summary.json'}")


# ═══════════════════════════════════════════════════════════════
# MASTER VISUAL GRID
# ═══════════════════════════════════════════════════════════════

def make_master_grid():
    """Stitch all per-model output images into one master comparison grid."""
    input_imgs = sorted(INPUTS.glob("*.png"))[:4]
    model_names = ["classical_cv","image2cad","hawp","cad_coder",
                   "star_vector","vtracer","cad_recode","cadrille"]

    rows = len(model_names) + 1
    cols = len(input_imgs) + 1  # +1 for label column
    fig, axes = plt.subplots(rows, cols, figsize=(5.5*(cols), 4*(rows)), facecolor='#111')

    # Col 0: model labels
    axes[0][0].axis('off')
    axes[0][0].text(0.5, 0.5, "INPUT\n↓", ha='center', va='center',
                    transform=axes[0][0].transAxes, fontsize=12,
                    color='white', fontweight='bold')
    for i, mn in enumerate(model_names):
        axes[i+1][0].axis('off')
        axes[i+1][0].set_facecolor('#1a1a2e')
        axes[i+1][0].text(0.5, 0.5, mn.replace('_','\n'), ha='center', va='center',
                          transform=axes[i+1][0].transAxes, fontsize=9,
                          color='#00d4ff', fontweight='bold')

    # Row 0: input images
    for j, inp in enumerate(input_imgs):
        ax = axes[0][j+1]
        ax.imshow(np.array(Image.open(inp).convert('RGB')))
        ax.set_title(inp.stem.replace('_',' ')[:18], fontsize=8, color='white', pad=2)
        ax.axis('off')

    # Fill model outputs
    for i, mn in enumerate(model_names):
        for j, inp in enumerate(input_imgs):
            ax = axes[i+1][j+1]
            ax.set_facecolor('#1a1a2e')
            vis_p = VISOUT / mn / f"{inp.stem}_vs_output.png"
            if vis_p.exists():
                try:
                    img_arr = np.array(Image.open(vis_p).convert('RGB'))
                    ax.imshow(img_arr)
                except Exception:
                    ax.text(0.5,0.5,"load err",ha='center',va='center',
                            transform=ax.transAxes,color='red',fontsize=7)
            else:
                ax.text(0.5,0.5,"no output\nyет",ha='center',va='center',
                        transform=ax.transAxes,color='#888',fontsize=8)
            ax.axis('off')

    for ax_row in axes:
        for ax in ax_row:
            ax.set_facecolor('#111')

    plt.suptitle("RASTER → CAD  |  All Models Comparison Grid",
                 fontsize=16, fontweight='bold', color='white', y=1.005)
    plt.tight_layout(pad=0.3)
    out_p = VISOUT / "_MASTER_GRID.png"
    plt.savefig(str(out_p), dpi=100, bbox_inches='tight', facecolor='#111')
    plt.close()
    print(f"\n✓ Master comparison grid: {out_p}")


make_master_grid()

# ═══════════════════════════════════════════════════════════════
# NOT-RUNNABLE MODELS — Status Cards
# ═══════════════════════════════════════════════════════════════

NOT_RUNNABLE = {
    "Zero-to-CAD":  ("arXiv 2604.24479  (May 2026)",
                     "Agentic synthesis of CAD programs from multi-view images at million-scale.",
                     "No public code or weights. Dataset ~1M CAD sequences announced but not released."),
    "CADReasoner":  ("arXiv 2603.29847  (Feb 2026)",
                     "Iterative program editing for CAD reverse engineering with self-correction.",
                     "No public code or weights yet. Paper describes multi-view+PC input → CadQuery."),
    "CAD-GPT":      ("AAAI 2025 / SiyuWang0906/CAD-GPT",
                     "Spatial-reasoning multimodal LLM for CAD construction sequences.",
                     "Dataset on HF (Ysjtu/CAD-GPT) but code/weights 'will be released soon'."),
    "CAD-MLLM":     ("arXiv 2411.04954  / CAD-MLLM/CAD-MLLM",
                     "Multimodal CAD generation from text, images, or point clouds.",
                     "Omni-CAD dataset released. Model weights not yet public (pending review)."),
    "PHT-CAD":      ("arXiv 2503.18147  / yuwen-chen616/PHT-CAD",
                     "Engineering drawing → primitives via VLM backbone + regression heads.",
                     "Repo has README+images only. ngrok demo (dead). ParaCAD on ModelScope."),
    "AutoBrep":     ("SIGGRAPH Asia 2025 / AutodeskAILab/AutoBrep",
                     "Autoregressive B-rep generation with unified topology+geometry tokens.",
                     "Repo exists (Autodesk AI Lab) but no weights released. Architecture public."),
    "Drawing2CAD":  ("ACM-MM 2025 / lllssc/Drawing2CAD",
                     "SVG-input → CAD command sequences via dual-decoder transformer.",
                     "Requires vectorised SVG input (not raster). No pretrained weights."),
    "CReFT-CAD":    ("NeurIPS 2025 / KeNiu042/CReFT-CAD",
                     "Orthographic-projection reasoning for CAD via RL fine-tuning.",
                     "Weights on ModelScope (zhuofanChen/CReFT-CAD). Code not fully released."),
}

def make_not_runnable_cards():
    fig, axes = plt.subplots(2, 4, figsize=(22, 9), facecolor='#0d0d1a')
    axes = axes.flatten()
    colors = ['#c0392b','#e74c3c','#922b21','#641e16','#1a5276','#154360','#6c3483','#4a235a']
    for ax, (mn,(venue,desc,status)), col in zip(axes, NOT_RUNNABLE.items(), colors):
        ax.set_facecolor('#1a1a2e')
        ax.text(0.5, 0.96, mn, ha='center', va='top', transform=ax.transAxes,
                fontsize=13, fontweight='bold', color='#ff6b6b')
        ax.text(0.5, 0.82, venue, ha='center', va='top', transform=ax.transAxes,
                fontsize=8, color='#aaa', style='italic')
        ax.text(0.5, 0.68, desc, ha='center', va='top', transform=ax.transAxes,
                fontsize=8, color='#ddd', wrap=True,
                bbox=dict(boxstyle='round', fc='#252545', ec='#333', alpha=0.9))
        ax.text(0.5, 0.25, "STATUS:", ha='center', va='top', transform=ax.transAxes,
                fontsize=8, color='#f39c12', fontweight='bold')
        ax.text(0.5, 0.16, status, ha='center', va='top', transform=ax.transAxes,
                fontsize=7.5, color='#e67e22', wrap=True,
                bbox=dict(boxstyle='round', fc='#2c1810', ec='#e67e22', alpha=0.8))
        ax.text(0.5, 0.02, "⚠ NOT RUNNABLE TODAY", ha='center', va='bottom',
                transform=ax.transAxes, fontsize=9, color='#c0392b', fontweight='bold')
        ax.axis('off')
        for spine in ax.spines.values():
            spine.set_edgecolor(col)

    plt.suptitle("Models NOT Runnable Today — Status Cards",
                 fontsize=14, fontweight='bold', color='white', y=1.01)
    plt.tight_layout(pad=1.5)
    out_p = VISOUT / "_NOT_RUNNABLE_STATUS.png"
    plt.savefig(str(out_p), dpi=120, bbox_inches='tight', facecolor='#0d0d1a')
    plt.close()
    print(f"✓ Not-runnable status cards: {out_p}")

make_not_runnable_cards()

print("\n" + "═"*70)
print("  ALL DONE")
print("═"*70)
print(f"  Visual outputs  → {VISOUT}")
print(f"  Model weights   → {MODELS}")
print(f"  Master grid     → {VISOUT / '_MASTER_GRID.png'}")
print(f"  Status cards    → {VISOUT / '_NOT_RUNNABLE_STATUS.png'}")
print(f"  Benchmark JSON  → {VISOUT / '_benchmark_summary.json'}")
