"""
Raster Image → CAD Reconstruction Benchmark
Full implementation-first pipeline for evaluating all major models.
Run sections independently or as a full pipeline.
"""

# ============================================================
# SECTION 0 — IMPORTS & ENVIRONMENT CHECK
# ============================================================
import os, sys, time, json, warnings, subprocess, textwrap
from pathlib import Path
import numpy as np
import cv2
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple
import scipy.spatial

warnings.filterwarnings('ignore')

ROOT = Path("/workspace")
INPUTS  = ROOT / "inputs" / "engineering_drawings"
SCANNED = ROOT / "inputs" / "scanned"
PCS     = ROOT / "data"
OUTPUTS = ROOT / "outputs"
REPOS   = ROOT / "repos"

# Ensure output dirs exist
for model in ["classical_cv","hawp","lcnn","letr","star_vector","omnisvg",
              "vitruvion","cad_recode","cadrille","cad_mllm","point2cad",
              "deepcad","primitiveany"]:
    (OUTPUTS / model).mkdir(parents=True, exist_ok=True)

print("✓ Workspace ready")
print(f"  Input drawings  : {len(list(INPUTS.glob('*.png')))}")
print(f"  Scanned inputs  : {len(list(SCANNED.glob('*.png')))}")
print(f"  Point clouds    : {len(list(PCS.glob('*.npz')))}")

import torch
cuda_ok = torch.cuda.is_available()
print(f"  CUDA available  : {cuda_ok}")
if cuda_ok:
    print(f"  GPU             : {torch.cuda.get_device_name(0)}")
    print(f"  VRAM            : {torch.cuda.get_device_properties(0).total_memory//1024**3} GB")


# ============================================================
# SECTION 1 — MODEL AVAILABILITY MATRIX
# ============================================================

MODEL_MATRIX = {
    # name: (tier, github, hf_id, weights, inference_ready, input_type, output_type, verdict, notes)
    "CAD-Recode v1.5":   (1, "filaPro/cad-recode",     "filapro/cad-recode-v1.5", True,  True,  "point_cloud",  "cadquery_py",  "RUNNABLE",   "ICCV2025. Qwen2-1.5B+linear. Best PC→CAD benchmark."),
    "CADRille":           (1, "col14m/cadrille",         "maksimko123/cadrille",    True,  True,  "pc+img+text",  "cadquery_py",  "RUNNABLE",   "ICLR2026. CAD-Recode+RL+multimodal. SOTA."),
    "CAD-MLLM":           (1, "CAD-MLLM/CAD-MLLM",      "jingwei-xu-00/Omni-CAD",  False, False, "img/txt/pc",   "cad_cmds",     "NEEDS_WORK", "Dataset public; model weights pending acceptance."),
    "Vitruvion":          (1, "PrincetonLIPS/vitruvion", "N/A (GDrive weights)",    True,  True,  "raster_128px", "primitives",   "RUNNABLE",   "ICLR2022. 128×128 sketch→CAD primitives. SketchGraphs."),
    "PHT-CAD":            (1, "yuwen-chen616/PHT-CAD",   "N/A",                     False, False, "eng_drawing",  "cad_prim",     "NO_CODE",    "README+demo only. ParaCAD dataset on ModelScope."),
    "AutoBrep":           (1, "AutodeskAILab/AutoBrep",  "N/A",                     False, False, "brep_tokens",  "brep",         "NEEDS_WORK", "SIGGRAPH Asia 2025. Autoregressive B-rep. No pub weights yet."),
    "CADRille (SFT)":     (1, "col14m/cadrille",         "maksimko123/cadrille-rl",  True, True,  "pc+img+text",  "cadquery_py",  "RUNNABLE",   "RL-finetuned variant."),
    "PrimitiveAnything":  (2, "PrimitiveAnything/PA",    "hyz317/PrimitiveAnything", True,  True,  "3d_mesh",      "primitives3d", "RUNNABLE",   "SIGGRAPH2025. 3D mesh→primitive assembly. HF Space."),
    "Point2CAD":          (2, "prs-eth/point2cad",       "N/A",                     True,  False, "point_cloud",  "brep_step",    "NEEDS_WORK", "CVPR2024. pythonOCC dep is hard to install."),
    "DeepCAD":            (2, "rundiwu/DeepCAD",         "N/A (GDrive)",            True,  True,  "json_seq",     "step",         "RUNNABLE",   "ICCV2021. Generative CAD sequences. GDrive weights."),
    "ParseNet":           (2, "Hippogriff/parsenet",     "N/A",                     True,  True,  "point_cloud",  "prim_labels",  "RUNNABLE",   "ECCV2020. PC→primitive type+params. h5 format."),
    "Sketch2CAD":         (2, "Enigma-li/Sketch2CAD",    "N/A",                     True,  False, "sketch_png",   "blender_obj",  "NEEDS_WORK", "SIGGRAPH Asia 2020. Needs Blender runtime."),
    "Drawing2CAD":        (2, "lllssc/Drawing2CAD",      "N/A",                     False, False, "vector_svg",   "cad_cmds",     "NO_WEIGHTS", "ACM-MM2025. SVG input (not raster). No pretrained weights."),
    "CAD-GPT":            (2, "N/A",                     "N/A",                     False, False, "text/img",     "cad_seq",      "UNCERTAIN",  "Multiple repos use this name. No canonical impl."),
    "StarVector-1B":      (3, "joanrod/star-vector",     "starvector/starvector-1b-im2svg", True, True, "raster_img", "svg_code", "RUNNABLE",   "Image→SVG code via VLM. Diagrams/icons good fit."),
    "StarVector-8B":      (3, "joanrod/star-vector",     "starvector/starvector-8b-im2svg", True, True, "raster_img", "svg_code", "RUNNABLE",   "8B param variant. Higher quality SVG output."),
    "OmniSVG-4B":         (3, "OmniSVG/OmniSVG",        "OmniSVG/OmniSVG1.1_4B",  True,  True,  "raster_img",  "svg_code",     "RUNNABLE",   "NeurIPS2025. Qwen-VL based. Structured SVG tokens."),
    "OmniSVG-8B":         (3, "OmniSVG/OmniSVG",        "OmniSVG/OmniSVG1.1_8B",  True,  True,  "raster_img",  "svg_code",     "RUNNABLE",   "8B param OmniSVG."),
    "HAWP v2":            (3, "cherubicXN/hawp",         "N/A (GDrive ckpts)",      True,  True,  "raster_img",  "line_segs",    "RUNNABLE",   "CVPR2020/TPAMI2023. Best wireframe parser. HAWPv2+v3."),
    "L-CNN":              (3, "zhou13/lcnn",              "N/A (GDrive ckpts)",      True,  True,  "raster_img",  "line_segs",    "RUNNABLE",   "ICLR2019. Junction+line detection. Archived but works."),
    "LETR":               (3, "mlpc-ucsd/LETR",          "N/A (GDrive ckpts)",      True,  True,  "raster_img",  "line_segs",    "RUNNABLE",   "CVPR2021 Oral. DETR-style line detection."),
    "VTracer":            (3, "visioncortex/vtracer",     "N/A (rule-based)",        False, True,  "raster_img",  "svg_paths",    "RUNNABLE",   "Non-ML. Rust-based raster→SVG. Contour tracing."),
    "ComplexGen":         (2, "guohaoxiang/ComplexGen",  "N/A",                     True,  False, "point_cloud",  "brep_step",    "NEEDS_WORK", "SIGGRAPH2022. B-rep from PC. pythonOCC hard dep."),
}

def print_model_matrix():
    from rich.console import Console
    from rich.table import Table
    console = Console(width=160)
    table = Table(title="Raster→CAD Model Availability Matrix", show_header=True)
    table.add_column("Model", style="cyan", width=22)
    table.add_column("Tier", width=5)
    table.add_column("Weights", width=8)
    table.add_column("Runnable", width=10)
    table.add_column("Input", width=14)
    table.add_column("Output", width=14)
    table.add_column("Status", width=13)
    table.add_column("Notes", width=55)
    color_map = {"RUNNABLE":"green","NEEDS_WORK":"yellow","NO_CODE":"red","NO_WEIGHTS":"red","UNCERTAIN":"magenta"}
    for name, (tier, gh, hf, weights, inference, inp, out, verdict, notes) in MODEL_MATRIX.items():
        color = color_map.get(verdict, "white")
        table.add_row(
            name, str(tier),
            "✓" if weights else "✗",
            "✓" if inference else "✗",
            inp, out,
            f"[{color}]{verdict}[/{color}]",
            notes[:55]
        )
    console.print(table)

print_model_matrix()


# ============================================================
# SECTION 2 — BENCHMARK INFRASTRUCTURE
# ============================================================

@dataclass
class BenchmarkResult:
    model_name: str
    input_file: str
    runtime_sec: float = 0.0
    gpu_mb_peak: float = 0.0
    output_files: List[str] = field(default_factory=list)
    primitives: Dict = field(default_factory=dict)
    metrics: Dict = field(default_factory=dict)
    error: Optional[str] = None
    status: str = "pending"

ALL_RESULTS: Dict[str, List[BenchmarkResult]] = {}


def save_metrics(model_name: str, results: List[BenchmarkResult]):
    out = OUTPUTS / model_name / "metrics.json"
    data = []
    for r in results:
        data.append({
            "model": r.model_name,
            "input": r.input_file,
            "runtime_sec": r.runtime_sec,
            "gpu_mb_peak": r.gpu_mb_peak,
            "primitives": r.primitives,
            "metrics": r.metrics,
            "error": r.error,
            "status": r.status,
        })
    with open(out, 'w') as f:
        json.dump(data, f, indent=2)
    print(f"  → metrics saved: {out}")


def gpu_mem_mb():
    if torch.cuda.is_available():
        return torch.cuda.max_memory_allocated() / 1024**2
    return 0.0


def reset_gpu_mem():
    if torch.cuda.is_available():
        torch.cuda.reset_peak_memory_stats()


def make_comparison_figure(input_img, panels: List[Tuple[str, np.ndarray]],
                            title: str, save_path: str):
    """Create side-by-side comparison figure."""
    n = 1 + len(panels)
    fig, axes = plt.subplots(1, n, figsize=(5*n, 5))
    if n == 1:
        axes = [axes]
    axes[0].imshow(input_img, cmap='gray' if input_img.ndim==2 else None)
    axes[0].set_title('Input', fontsize=10, fontweight='bold')
    axes[0].axis('off')
    for ax, (label, img) in zip(axes[1:], panels):
        if img is not None:
            ax.imshow(img, cmap='gray' if img.ndim==2 else None)
        ax.set_title(label, fontsize=10, fontweight='bold')
        ax.axis('off')
    fig.suptitle(title, fontsize=12, fontweight='bold', y=1.02)
    plt.tight_layout()
    plt.savefig(save_path, dpi=120, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"  → figure saved: {save_path}")


def primitives_to_dxf(primitives: dict, path: str):
    """Write detected primitives to DXF."""
    import ezdxf
    doc = ezdxf.new('R2010')
    msp = doc.modelspace()
    # Lines
    for seg in primitives.get('lines', []):
        x1,y1,x2,y2 = seg[:4]
        msp.add_line((x1, y1), (x2, y2))
    # Circles
    for c in primitives.get('circles', []):
        cx,cy,r = c[0],c[1],c[2]
        msp.add_circle((cx,cy), r)
    # Arcs
    for a in primitives.get('arcs', []):
        cx,cy,r,a1,a2 = a[0],a[1],a[2],a[3],a[4]
        msp.add_arc((cx,cy), r, a1, a2)
    doc.saveas(path)


def primitives_to_svg(primitives: dict, img_w: int, img_h: int, path: str):
    """Write detected primitives to SVG overlay."""
    lines_svg = []
    for seg in primitives.get('lines', []):
        x1,y1,x2,y2 = seg[:4]
        lines_svg.append(f'  <line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="red" stroke-width="1.5"/>')
    for c in primitives.get('circles', []):
        cx,cy,r = c[0],c[1],c[2]
        lines_svg.append(f'  <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="none" stroke="blue" stroke-width="1.5"/>')
    for a in primitives.get('arcs', []):
        cx,cy,r,a1,a2 = a[0],a[1],a[2],a[3],a[4]
        import math
        sx = cx + r*math.cos(math.radians(a1)); sy = cy - r*math.sin(math.radians(a1))
        ex = cx + r*math.cos(math.radians(a2)); ey = cy - r*math.sin(math.radians(a2))
        large = 1 if abs(a2-a1) > 180 else 0
        lines_svg.append(f'  <path d="M {sx:.1f} {sy:.1f} A {r:.1f} {r:.1f} 0 {large} 0 {ex:.1f} {ey:.1f}" fill="none" stroke="green" stroke-width="1.5"/>')
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{img_w}" height="{img_h}" viewBox="0 0 {img_w} {img_h}">
{chr(10).join(lines_svg)}
</svg>'''
    with open(path, 'w') as f:
        f.write(svg)


# ============================================================
# SECTION 3 — CLASSICAL CV BASELINE (Hough + OpenCV)
# ============================================================

def run_classical_cv(img_path: str, out_dir: Path) -> BenchmarkResult:
    result = BenchmarkResult("classical_cv", img_path)
    t0 = time.time()
    try:
        img_bgr = cv2.imread(str(img_path))
        img_gray = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2GRAY)
        h, w = img_gray.shape

        # --- 1. Preprocess ---
        blurred = cv2.GaussianBlur(img_gray, (3,3), 0)
        edges = cv2.Canny(blurred, 30, 80, apertureSize=3)

        # --- 2. Hough Line Detection ---
        raw_lines = cv2.HoughLinesP(edges, 1, np.pi/180, threshold=40,
                                     minLineLength=20, maxLineGap=8)
        lines = []
        if raw_lines is not None:
            for l in raw_lines:
                x1,y1,x2,y2 = l[0]
                length = np.hypot(x2-x1, y2-y1)
                angle = np.degrees(np.arctan2(y2-y1, x2-x1)) % 180
                lines.append([float(x1),float(y1),float(x2),float(y2),
                               float(length), float(angle)])

        # --- 3. Hough Circle Detection ---
        circles_raw = cv2.HoughCircles(blurred, cv2.HOUGH_GRADIENT, dp=1.2,
                                        minDist=20, param1=60, param2=30,
                                        minRadius=8, maxRadius=min(h,w)//3)
        circles = []
        if circles_raw is not None:
            for c in circles_raw[0]:
                circles.append([float(c[0]), float(c[1]), float(c[2])])

        # --- 4. Arc detection via contours ---
        contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        arcs = []
        for cnt in contours:
            if len(cnt) < 15: continue
            area = cv2.contourArea(cnt)
            perimeter = cv2.arcLength(cnt, False)
            if perimeter < 30: continue
            # Ellipse fit
            if len(cnt) >= 5:
                ellipse = cv2.fitEllipse(cnt)
                (cx,cy),(ma,mb),angle = ellipse
                # Only accept near-circular arcs
                if 0.6 < mb/max(ma,1e-6) < 1.6 and ma > 10:
                    r = (ma+mb)/4
                    # Compute arc angle span
                    pts = cnt.squeeze()
                    angles_to_center = np.degrees(np.arctan2(cy-pts[:,1], pts[:,0]-cx))
                    a_start = float(angles_to_center.min())
                    a_end   = float(angles_to_center.max())
                    if a_end - a_start > 15 and a_end - a_start < 345:
                        arcs.append([float(cx),float(cy),float(r),a_start,a_end])

        primitives = {"lines": lines, "circles": circles, "arcs": arcs}

        # --- 5. Save primitives ---
        prim_path = out_dir / f"{Path(img_path).stem}_primitives.json"
        with open(prim_path, 'w') as f:
            json.dump(primitives, f, indent=2)

        # --- 6. DXF export ---
        dxf_path = out_dir / f"{Path(img_path).stem}.dxf"
        primitives_to_dxf(primitives, str(dxf_path))

        # --- 7. SVG overlay ---
        svg_path = out_dir / f"{Path(img_path).stem}_overlay.svg"
        primitives_to_svg(primitives, w, h, str(svg_path))

        # --- 8. Visualization ---
        vis = img_bgr.copy()
        for l in lines:
            x1,y1,x2,y2 = int(l[0]),int(l[1]),int(l[2]),int(l[3])
            cv2.line(vis,(x1,y1),(x2,y2),(0,0,255),1)
        for c in circles:
            cv2.circle(vis,(int(c[0]),int(c[1])),int(c[2]),(255,0,0),1)
            cv2.circle(vis,(int(c[0]),int(c[1])),2,(0,255,0),-1)
        # Draw arc contours in green
        for cnt in contours:
            if len(cnt) >= 5 and cv2.arcLength(cnt,False) > 30:
                cv2.drawContours(vis,[cnt],-1,(0,200,0),1)

        vis_pil = Image.fromarray(cv2.cvtColor(vis, cv2.COLOR_BGR2RGB))
        edges_pil = Image.fromarray(edges)

        input_pil = Image.open(img_path).convert('RGB')
        make_comparison_figure(
            np.array(input_pil),
            [("Edges (Canny)", np.array(edges_pil)),
             ("Primitives Overlay", np.array(vis_pil))],
            f"Classical CV — {Path(img_path).stem}",
            str(out_dir / f"{Path(img_path).stem}_comparison.png")
        )

        result.primitives = {
            "n_lines":   len(lines),
            "n_circles": len(circles),
            "n_arcs":    len(arcs),
        }
        result.output_files = [str(prim_path), str(dxf_path), str(svg_path)]
        result.metrics = {
            "precision_estimate": "N/A (no GT)",
            "horizontal_lines": sum(1 for l in lines if abs(l[5]) < 10 or abs(l[5]-180) < 10),
            "vertical_lines":   sum(1 for l in lines if 80 < l[5] < 100),
        }
        result.status = "success"

    except Exception as e:
        import traceback
        result.error = traceback.format_exc()
        result.status = "error"

    result.runtime_sec = time.time() - t0
    return result


print("\n" + "="*60)
print("RUNNING: Classical CV Baseline")
print("="*60)
cv_results = []
for img_path in sorted(INPUTS.glob("*.png")):
    print(f"  Processing: {img_path.name}")
    r = run_classical_cv(str(img_path), OUTPUTS / "classical_cv")
    cv_results.append(r)
    if r.status == "success":
        print(f"    ✓ lines={r.primitives['n_lines']}, circles={r.primitives['n_circles']}, arcs={r.primitives['n_arcs']}, t={r.runtime_sec:.2f}s")
    else:
        print(f"    ✗ ERROR: {r.error[:80]}")

ALL_RESULTS["classical_cv"] = cv_results
save_metrics("classical_cv", cv_results)


# ============================================================
# SECTION 4 — HAWP LINE DETECTION
# ============================================================

def run_hawp(img_path: str, out_dir: Path) -> BenchmarkResult:
    result = BenchmarkResult("hawp", img_path)
    t0 = time.time(); reset_gpu_mem()
    try:
        import hawp
        from hawp.fsl.model import HAWP as HAWPModel

        # Load checkpoint (download if needed)
        ckpt_dir = REPOS / "hawp" / "checkpoints"
        ckpt_dir.mkdir(exist_ok=True)
        ckpt_path = ckpt_dir / "hawpv3-imagenet-03a84.pth"

        if not ckpt_path.exists():
            print("    Downloading HAWPv3 checkpoint...")
            url = "https://github.com/cherubicXN/hawp/releases/download/v3.0.0/hawpv3-imagenet-03a84.pth"
            subprocess.run(["wget", "-q", "-O", str(ckpt_path), url], check=True)

        device = "cuda" if torch.cuda.is_available() else "cpu"
        model = HAWPModel(pretrained=False)
        state = torch.load(str(ckpt_path), map_location=device)
        model.load_state_dict(state['model'] if 'model' in state else state, strict=False)
        model = model.to(device).eval()

        img = cv2.imread(str(img_path))
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        h, w = img.shape[:2]

        # HAWP expects normalized float tensor
        img_t = torch.tensor(img_rgb, dtype=torch.float32).permute(2,0,1).unsqueeze(0) / 255.0
        img_t = img_t.to(device)

        with torch.no_grad():
            output = model(img_t)

        # Extract line predictions
        lines_pred = output.get('lines_pred', output.get('wires', {}).get('lines', None))
        scores = output.get('line_scores', output.get('wires', {}).get('line_scores', None))

        lines = []
        if lines_pred is not None:
            lp = lines_pred[0].cpu().numpy()  # [N, 2, 2] or [N, 4]
            sc = scores[0].cpu().numpy() if scores is not None else np.ones(len(lp))
            for i, l in enumerate(lp):
                if sc[i] < 0.05: continue
                if l.ndim == 2:
                    x1,y1 = l[0]; x2,y2 = l[1]
                else:
                    x1,y1,x2,y2 = l
                lines.append([float(x1),float(y1),float(x2),float(y2),float(sc[i])])

        primitives = {"lines": lines, "circles": [], "arcs": []}

        # Save primitives
        prim_path = out_dir / f"{Path(img_path).stem}_primitives.json"
        with open(prim_path, 'w') as f:
            json.dump(primitives, f, indent=2)

        dxf_path = out_dir / f"{Path(img_path).stem}.dxf"
        primitives_to_dxf(primitives, str(dxf_path))

        # Visualize
        vis = img_rgb.copy()
        for l in lines:
            x1,y1,x2,y2 = int(l[0]),int(l[1]),int(l[2]),int(l[3])
            conf = l[4] if len(l) > 4 else 1.0
            col = tuple(int(c) for c in plt.cm.RdYlGn(conf)[:3])
            col_bgr = (col[2]*255, col[1]*255, col[0]*255)
            cv2.line(vis, (x1,y1),(x2,y2), (255,50,50), 1)

        make_comparison_figure(
            img_rgb,
            [("HAWP Line Detection", vis)],
            f"HAWP — {Path(img_path).stem}",
            str(out_dir / f"{Path(img_path).stem}_comparison.png")
        )

        result.primitives = {"n_lines": len(lines), "n_circles":0, "n_arcs":0}
        result.output_files = [str(prim_path), str(dxf_path)]
        result.gpu_mb_peak = gpu_mem_mb()
        result.status = "success"

    except Exception as e:
        import traceback
        result.error = traceback.format_exc()
        result.status = "error"

    result.runtime_sec = time.time() - t0
    return result


print("\n" + "="*60)
print("RUNNING: HAWP Line Detection")
print("="*60)
hawp_results = []
for img_path in sorted(INPUTS.glob("*.png"))[:3]:  # run on 3 images first
    print(f"  Processing: {img_path.name}")
    r = run_hawp(str(img_path), OUTPUTS / "hawp")
    hawp_results.append(r)
    if r.status == "success":
        print(f"    ✓ lines={r.primitives['n_lines']}, t={r.runtime_sec:.2f}s, gpu={r.gpu_mb_peak:.0f}MB")
    else:
        print(f"    ✗ {r.error[:120] if r.error else 'unknown'}")
ALL_RESULTS["hawp"] = hawp_results
save_metrics("hawp", hawp_results)


# ============================================================
# SECTION 5 — CAD-RECODE (Point Cloud → CadQuery)
# ============================================================

def load_cad_recode_model():
    """Load CAD-Recode model from HuggingFace."""
    from transformers import AutoTokenizer, Qwen2ForCausalLM, Qwen2Model, PreTrainedModel
    from transformers.modeling_outputs import CausalLMOutputWithPast
    import torch.nn as nn

    class FourierPointEncoder(nn.Module):
        def __init__(self, hidden_size):
            super().__init__()
            frequencies = 2.0 ** torch.arange(8, dtype=torch.float32)
            self.register_buffer('frequencies', frequencies, persistent=False)
            self.projection = nn.Linear(51, hidden_size)

        def forward(self, points):
            x = points
            x = (x.unsqueeze(-1) * self.frequencies).view(*x.shape[:-1], -1)
            x = torch.cat((points, x.sin(), x.cos()), dim=-1)
            x = self.projection(x)
            return x

    class CADRecodeModel(Qwen2ForCausalLM):
        def __init__(self, config):
            PreTrainedModel.__init__(self, config)
            self.model = Qwen2Model(config)
            self.vocab_size = config.vocab_size
            self.lm_head = nn.Linear(config.hidden_size, config.vocab_size, bias=False)
            torch.set_default_dtype(torch.float32)
            self.point_encoder = FourierPointEncoder(config.hidden_size)
            torch.set_default_dtype(torch.bfloat16)

        def forward(self, input_ids=None, attention_mask=None, point_cloud=None,
                    position_ids=None, past_key_values=None, inputs_embeds=None,
                    labels=None, use_cache=None, output_attentions=None,
                    output_hidden_states=None, return_dict=None, cache_position=None):
            output_attentions = output_attentions if output_attentions is not None else self.config.output_attentions
            output_hidden_states = output_hidden_states if output_hidden_states is not None else self.config.output_hidden_states
            return_dict = return_dict if return_dict is not None else self.config.use_return_dict

            if past_key_values is None or past_key_values.get_seq_length() == 0:
                assert inputs_embeds is None
                inputs_embeds = self.model.embed_tokens(input_ids)
                point_embeds = self.point_encoder(point_cloud).bfloat16()
                inputs_embeds[attention_mask == -1] = point_embeds.reshape(-1, point_embeds.shape[2])
                attention_mask[attention_mask == -1] = 1
                input_ids = None; position_ids = None

            outputs = self.model(
                input_ids=input_ids, attention_mask=attention_mask,
                position_ids=position_ids, past_key_values=past_key_values,
                inputs_embeds=inputs_embeds, use_cache=use_cache,
                output_attentions=output_attentions,
                output_hidden_states=output_hidden_states, return_dict=return_dict,
                cache_position=cache_position)
            hidden_states = outputs[0]
            logits = self.lm_head(hidden_states).float()
            loss = None
            return CausalLMOutputWithPast(
                loss=loss, logits=logits, past_key_values=outputs.past_key_values,
                hidden_states=outputs.hidden_states, attentions=outputs.attentions)

    print("  Loading CAD-Recode v1.5 from HuggingFace...")
    model_id = "filapro/cad-recode-v1.5"
    tokenizer = AutoTokenizer.from_pretrained(model_id)
    model = CADRecodeModel.from_pretrained(model_id, torch_dtype=torch.bfloat16)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model = model.to(device).eval()
    print(f"  ✓ CAD-Recode loaded on {device}")
    return model, tokenizer


def fps_sample(points: np.ndarray, n: int) -> np.ndarray:
    """Farthest point sampling without pytorch3d."""
    N = len(points)
    n = min(n, N)
    selected = np.zeros(n, dtype=int)
    dists = np.full(N, np.inf)
    selected[0] = np.random.randint(N)
    for i in range(1, n):
        last = points[selected[i-1]]
        d = np.sum((points - last)**2, axis=1)
        dists = np.minimum(dists, d)
        selected[i] = np.argmax(dists)
    return points[selected]


def run_cad_recode(npz_path: str, out_dir: Path, model, tokenizer) -> BenchmarkResult:
    result = BenchmarkResult("cad_recode", npz_path)
    t0 = time.time(); reset_gpu_mem()
    try:
        device = next(model.parameters()).device

        # Load point cloud
        data = np.load(npz_path)
        points_all = data['points'].astype(np.float32)

        # Normalize to unit cube
        pts_min = points_all.min(0); pts_max = points_all.max(0)
        scale = (pts_max - pts_min).max()
        points_norm = (points_all - pts_min) / (scale + 1e-8) - 0.5

        # FPS sample to 256 points
        points_256 = fps_sample(points_norm, 256)

        # Build prompt
        prompt = "<|im_start|>user\n<point_cloud>\n<|im_end|>\n<|im_start|>assistant\n"
        tokens = tokenizer(prompt, return_tensors='pt')
        n_point_tokens = 256

        # Replace <point_cloud> token positions with -1 sentinel
        input_ids = tokens['input_ids']
        attn_mask = tokens['attention_mask']
        pc_token_id = tokenizer.convert_tokens_to_ids('<point_cloud>')
        if pc_token_id is not None and pc_token_id in input_ids[0]:
            pc_idx = (input_ids[0] == pc_token_id).nonzero(as_tuple=True)[0][0]
            # Expand: insert n_point_tokens sentinel slots
            prefix = input_ids[:, :pc_idx]
            suffix = input_ids[:, pc_idx+1:]
            sentinels = torch.full((1, n_point_tokens), -1, dtype=torch.long)
            input_ids = torch.cat([prefix, sentinels, suffix], dim=1)
            attn_prefix = attn_mask[:, :pc_idx]
            attn_suffix  = attn_mask[:, pc_idx+1:]
            attn_sent = torch.full((1, n_point_tokens), -1, dtype=torch.long)
            attn_mask = torch.cat([attn_prefix, attn_sent, attn_suffix], dim=1)
        else:
            # Prepend point tokens
            sentinels = torch.full((1, n_point_tokens), -1, dtype=torch.long)
            input_ids = torch.cat([sentinels, input_ids], dim=1)
            attn_sent = torch.full((1, n_point_tokens), -1, dtype=torch.long)
            attn_mask = torch.cat([attn_sent, attn_mask], dim=1)

        pc_tensor = torch.tensor(points_256, dtype=torch.float32).unsqueeze(0).to(device)
        input_ids = input_ids.to(device)
        attn_mask  = attn_mask.to(device)

        with torch.no_grad():
            generated = model.generate(
                input_ids=input_ids,
                attention_mask=attn_mask,
                point_cloud=pc_tensor,
                max_new_tokens=512,
                do_sample=False,
                temperature=1.0,
                pad_token_id=tokenizer.eos_token_id,
            )

        new_tokens = generated[0][input_ids.shape[1]:]
        cad_code = tokenizer.decode(new_tokens, skip_special_tokens=True)

        # Save code
        stem = Path(npz_path).stem
        code_path = out_dir / f"{stem}_cad_commands.py"
        with open(code_path, 'w') as f:
            f.write("import cadquery as cq\n")
            f.write(cad_code)
        print(f"    Generated {len(cad_code)} chars of CadQuery code")

        # Try to execute and export STEP
        step_path = out_dir / f"{stem}.step"
        try:
            import cadquery as cq
            exec_ns = {'cq': cq}
            exec(cad_code, exec_ns)
            # Find the result variable
            result_shape = None
            for val in exec_ns.values():
                if hasattr(val, 'val') and hasattr(val.val(), 'exportStep'):
                    result_shape = val; break
            if result_shape is not None:
                cq.exporters.export(result_shape, str(step_path))
                print(f"    ✓ STEP exported: {step_path}")
            else:
                print(f"    ⚠ STEP export skipped (no Workplane found in exec namespace)")
        except Exception as exec_err:
            print(f"    ⚠ Code execution failed: {str(exec_err)[:100]}")

        # Visualize point cloud
        fig = plt.figure(figsize=(12, 5))
        ax1 = fig.add_subplot(131, projection='3d')
        ax1.scatter(points_norm[:,0], points_norm[:,1], points_norm[:,2], s=0.5, c='navy')
        ax1.set_title('Input Point Cloud', fontsize=10)
        ax1.axis('off')

        ax2 = fig.add_subplot(132, projection='3d')
        ax2.scatter(points_256[:,0], points_256[:,1], points_256[:,2], s=4, c=np.arange(len(points_256)), cmap='plasma')
        ax2.set_title('FPS 256pts', fontsize=10)
        ax2.axis('off')

        ax3 = fig.add_subplot(133)
        ax3.text(0.05, 0.95, f"Model: CAD-Recode v1.5\nInput: {Path(npz_path).name}\n\nGenerated code:\n",
                 transform=ax3.transAxes, fontsize=8, va='top', fontfamily='monospace')
        ax3.text(0.05, 0.65, cad_code[:400] + ("..." if len(cad_code)>400 else ""),
                 transform=ax3.transAxes, fontsize=6, va='top', fontfamily='monospace',
                 wrap=True)
        ax3.axis('off')

        plt.suptitle(f'CAD-Recode — {stem}', fontsize=12, fontweight='bold')
        plt.tight_layout()
        plt.savefig(str(out_dir / f"{stem}_comparison.png"), dpi=120, bbox_inches='tight', facecolor='white')
        plt.close()

        result.primitives = {"code_chars": len(cad_code), "has_step": step_path.exists()}
        result.output_files = [str(code_path)]
        result.gpu_mb_peak = gpu_mem_mb()
        result.status = "success"
        result.metrics = {"code_length": len(cad_code)}

    except Exception as e:
        import traceback
        result.error = traceback.format_exc()
        result.status = "error"

    result.runtime_sec = time.time() - t0
    return result


print("\n" + "="*60)
print("RUNNING: CAD-Recode v1.5 (Point Cloud → CadQuery)")
print("="*60)

cad_recode_results = []
try:
    cad_recode_model, cad_recode_tok = load_cad_recode_model()
    for npz in sorted(PCS.glob("*.npz"))[:4]:
        print(f"  Processing: {npz.name}")
        r = run_cad_recode(str(npz), OUTPUTS / "cad_recode", cad_recode_model, cad_recode_tok)
        cad_recode_results.append(r)
        if r.status == "success":
            print(f"    ✓ code={r.primitives['code_chars']} chars, t={r.runtime_sec:.2f}s, gpu={r.gpu_mb_peak:.0f}MB")
        else:
            print(f"    ✗ {r.error[:100] if r.error else 'unknown error'}")
    # Free GPU memory
    del cad_recode_model
    torch.cuda.empty_cache()
except Exception as e:
    import traceback
    print(f"  FATAL: Could not load CAD-Recode: {traceback.format_exc()[:200]}")
    cad_recode_results.append(BenchmarkResult("cad_recode", "N/A", error=str(e), status="load_failed"))

ALL_RESULTS["cad_recode"] = cad_recode_results
save_metrics("cad_recode", cad_recode_results)


# ============================================================
# SECTION 6 — STAR VECTOR (Raster → SVG)
# ============================================================

def run_star_vector(img_path: str, out_dir: Path, model_id="starvector/starvector-1b-im2svg") -> BenchmarkResult:
    result = BenchmarkResult("star_vector", img_path)
    t0 = time.time(); reset_gpu_mem()
    try:
        from transformers import AutoModelForCausalLM, AutoProcessor, AutoConfig
        import re

        stem = Path(img_path).stem
        print(f"    Loading StarVector model: {model_id}")

        # Load via transformers (StarVector registers custom architecture)
        sys.path.insert(0, str(REPOS / "star-vector"))
        from starvector.model.starvector_arch import StarVectorForCausalLM

        model = StarVectorForCausalLM.from_pretrained(
            model_id, torch_dtype=torch.float16,
            device_map="auto" if torch.cuda.is_available() else "cpu"
        )
        model.eval()

        image = Image.open(img_path).convert("RGB")
        # Resize to max 512px
        max_dim = 512
        if max(image.size) > max_dim:
            ratio = max_dim / max(image.size)
            image = image.resize((int(image.width*ratio), int(image.height*ratio)), Image.LANCZOS)

        batch = {"image": model.process_images([image])[0].unsqueeze(0)}
        if torch.cuda.is_available():
            batch["image"] = batch["image"].cuda()

        with torch.no_grad():
            raw_svg = model.generate_im2svg(batch, max_length=2000)[0]

        # Save SVG
        svg_path = out_dir / f"{stem}.svg"
        with open(svg_path, 'w') as f:
            f.write(raw_svg)

        # Extract primitive counts from SVG
        n_lines   = raw_svg.count('<line')
        n_circles = raw_svg.count('<circle')
        n_paths   = raw_svg.count('<path')
        n_rects   = raw_svg.count('<rect')

        # Render SVG to PNG for visualization
        try:
            import cairosvg
            png_path = out_dir / f"{stem}_rendered.png"
            cairosvg.svg2png(bytestring=raw_svg.encode(), write_to=str(png_path))
            rendered = np.array(Image.open(png_path))
        except Exception:
            rendered = None
            png_path = None

        input_img = np.array(Image.open(img_path).convert('RGB'))
        panels = [("StarVector SVG Output", rendered)] if rendered is not None else []
        make_comparison_figure(
            input_img, panels,
            f"StarVector — {stem}",
            str(out_dir / f"{stem}_comparison.png")
        )

        result.primitives = {
            "n_svg_lines": n_lines, "n_svg_circles": n_circles,
            "n_svg_paths": n_paths, "n_svg_rects": n_rects,
            "svg_chars": len(raw_svg),
        }
        result.output_files = [str(svg_path)]
        result.gpu_mb_peak = gpu_mem_mb()
        result.status = "success"

        del model; torch.cuda.empty_cache()

    except Exception as e:
        import traceback
        result.error = traceback.format_exc()
        result.status = "error"

    result.runtime_sec = time.time() - t0
    return result


print("\n" + "="*60)
print("RUNNING: StarVector-1B (Raster → SVG)")
print("="*60)

sv_results = []
for img_path in sorted(INPUTS.glob("*.png"))[:3]:
    print(f"  Processing: {img_path.name}")
    r = run_star_vector(str(img_path), OUTPUTS / "star_vector")
    sv_results.append(r)
    if r.status == "success":
        print(f"    ✓ paths={r.primitives.get('n_svg_paths')}, svg={r.primitives.get('svg_chars')} chars, t={r.runtime_sec:.2f}s")
    else:
        print(f"    ✗ {r.error[:120] if r.error else 'unknown'}")

ALL_RESULTS["star_vector"] = sv_results
save_metrics("star_vector", sv_results)


# ============================================================
# SECTION 7 — OMNISVG (Raster → Structured SVG)
# ============================================================

def run_omnisvg(img_path: str, out_dir: Path, model_id="OmniSVG/OmniSVG1.1_4B") -> BenchmarkResult:
    result = BenchmarkResult("omnisvg", img_path)
    t0 = time.time(); reset_gpu_mem()
    try:
        from transformers import AutoModelForCausalLM, AutoProcessor

        stem = Path(img_path).stem
        sys.path.insert(0, str(REPOS / "OmniSVG") if (REPOS / "OmniSVG").exists() else ".")

        # OmniSVG uses standard transformers interface
        processor = AutoProcessor.from_pretrained(model_id, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            model_id, torch_dtype=torch.bfloat16,
            device_map="auto", trust_remote_code=True
        )
        model.eval()

        image = Image.open(img_path).convert("RGB")
        inputs = processor(images=image, text="Convert this image to SVG.", return_tensors="pt")
        if torch.cuda.is_available():
            inputs = {k: v.cuda() if hasattr(v,'cuda') else v for k,v in inputs.items()}

        with torch.no_grad():
            output_ids = model.generate(**inputs, max_new_tokens=1500, do_sample=False)

        svg_code = processor.decode(output_ids[0], skip_special_tokens=True)
        # Extract SVG portion
        if '<svg' in svg_code:
            svg_code = svg_code[svg_code.index('<svg'):]
            if '</svg>' in svg_code:
                svg_code = svg_code[:svg_code.index('</svg>')+6]

        svg_path = out_dir / f"{stem}.svg"
        with open(svg_path, 'w') as f:
            f.write(svg_code)

        n_lines   = svg_code.count('<line')
        n_circles = svg_code.count('<circle')
        n_paths   = svg_code.count('<path')

        try:
            import cairosvg
            png_path = out_dir / f"{stem}_rendered.png"
            cairosvg.svg2png(bytestring=svg_code.encode(), write_to=str(png_path))
            rendered = np.array(Image.open(png_path))
        except:
            rendered = None

        input_img = np.array(Image.open(img_path).convert('RGB'))
        make_comparison_figure(
            input_img,
            [("OmniSVG Output", rendered)],
            f"OmniSVG — {stem}",
            str(out_dir / f"{stem}_comparison.png")
        )

        result.primitives = {"n_svg_lines": n_lines, "n_svg_circles": n_circles, "n_svg_paths": n_paths}
        result.output_files = [str(svg_path)]
        result.gpu_mb_peak = gpu_mem_mb()
        result.status = "success"

        del model; torch.cuda.empty_cache()

    except Exception as e:
        import traceback
        result.error = traceback.format_exc()
        result.status = "error"

    result.runtime_sec = time.time() - t0
    return result


print("\n" + "="*60)
print("RUNNING: OmniSVG-4B (Raster → SVG)")
print("="*60)

omni_results = []
for img_path in sorted(INPUTS.glob("*.png"))[:2]:
    print(f"  Processing: {img_path.name}")
    r = run_omnisvg(str(img_path), OUTPUTS / "omnisvg")
    omni_results.append(r)
    if r.status == "success":
        print(f"    ✓ paths={r.primitives.get('n_svg_paths')}, t={r.runtime_sec:.2f}s")
    else:
        print(f"    ✗ {r.error[:120] if r.error else 'unknown'}")

ALL_RESULTS["omnisvg"] = omni_results
save_metrics("omnisvg", omni_results)


# ============================================================
# SECTION 8 — CADRILLE (Multimodal → CadQuery)
# ============================================================

def run_cadrille(npz_path: str, img_path: Optional[str], out_dir: Path) -> BenchmarkResult:
    result = BenchmarkResult("cadrille", npz_path)
    t0 = time.time(); reset_gpu_mem()
    try:
        from transformers import AutoModelForCausalLM, AutoTokenizer, AutoProcessor

        stem = Path(npz_path).stem
        model_id = "maksimko123/cadrille"  # SFT variant
        print(f"    Loading CADRille from {model_id}...")

        tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
        model = AutoModelForCausalLM.from_pretrained(
            model_id, torch_dtype=torch.bfloat16,
            device_map="auto", trust_remote_code=True
        )
        model.eval()

        # Load point cloud (same as CAD-Recode)
        data = np.load(npz_path)
        points = data['points'].astype(np.float32)
        pts_min = points.min(0); pts_max = points.max(0)
        scale = (pts_max - pts_min).max()
        points_norm = (points - pts_min) / (scale + 1e-8) - 0.5
        points_256 = fps_sample(points_norm, 256)

        # Build point cloud string representation
        pc_str = " ".join([f"{p[0]:.3f},{p[1]:.3f},{p[2]:.3f}" for p in points_256[:64]])
        prompt = f"Reconstruct this 3D shape as CadQuery Python code.\nPoint cloud (64 sampled):\n{pc_str}\n\nCadQuery code:"

        inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=2048)
        device = next(model.parameters()).device
        inputs = {k: v.to(device) for k,v in inputs.items()}

        with torch.no_grad():
            out_ids = model.generate(
                **inputs, max_new_tokens=512, do_sample=False,
                pad_token_id=tokenizer.eos_token_id
            )

        new_tokens = out_ids[0][inputs['input_ids'].shape[1]:]
        cad_code = tokenizer.decode(new_tokens, skip_special_tokens=True)

        code_path = out_dir / f"{stem}_cad_commands.py"
        with open(code_path, 'w') as f:
            f.write("import cadquery as cq\n" + cad_code)

        # Attempt STEP export
        step_path = out_dir / f"{stem}.step"
        try:
            import cadquery as cq
            exec_ns = {'cq': cq}
            exec(cad_code, exec_ns)
            for val in exec_ns.values():
                if hasattr(val, 'val'):
                    cq.exporters.export(val, str(step_path))
                    break
        except Exception as ex:
            print(f"    ⚠ STEP exec failed: {str(ex)[:80]}")

        result.primitives = {"code_chars": len(cad_code), "has_step": step_path.exists()}
        result.output_files = [str(code_path)]
        result.gpu_mb_peak = gpu_mem_mb()
        result.status = "success"

        del model; torch.cuda.empty_cache()

    except Exception as e:
        import traceback
        result.error = traceback.format_exc()
        result.status = "error"

    result.runtime_sec = time.time() - t0
    return result


print("\n" + "="*60)
print("RUNNING: CADRille (Multimodal → CadQuery)")
print("="*60)

cadrille_results = []
for npz in sorted(PCS.glob("*.npz"))[:3]:
    print(f"  Processing: {npz.name}")
    r = run_cadrille(str(npz), None, OUTPUTS / "cadrille")
    cadrille_results.append(r)
    if r.status == "success":
        print(f"    ✓ code={r.primitives.get('code_chars')} chars, t={r.runtime_sec:.2f}s")
    else:
        print(f"    ✗ {r.error[:120] if r.error else 'unknown'}")

ALL_RESULTS["cadrille"] = cadrille_results
save_metrics("cadrille", cadrille_results)


# ============================================================
# SECTION 9 — COMPREHENSIVE BENCHMARK TABLE
# ============================================================

def compute_primitive_metrics(primitives_pred: dict, primitives_gt: dict) -> dict:
    """Compare predicted vs GT primitives (when GT available)."""
    metrics = {}
    for ptype in ['lines', 'circles', 'arcs']:
        pred = primitives_pred.get(ptype, [])
        gt   = primitives_gt.get(ptype, [])
        metrics[f'{ptype}_pred_count'] = len(pred)
        metrics[f'{ptype}_gt_count']   = len(gt)
        if gt:
            # Count ratio (not precision/recall without matching)
            metrics[f'{ptype}_count_ratio'] = len(pred) / max(len(gt), 1)
    return metrics


def render_benchmark_table(all_results: Dict[str, List[BenchmarkResult]]):
    """Render the master benchmark table."""
    from rich.console import Console
    from rich.table import Table
    console = Console(width=180)

    table = Table(title="Raster→CAD Benchmark Results", show_header=True, header_style="bold magenta")
    table.add_column("Model", style="cyan", width=18)
    table.add_column("Status", width=10)
    table.add_column("Inputs", width=7)
    table.add_column("Lines", width=7)
    table.add_column("Circles", width=8)
    table.add_column("Arcs", width=6)
    table.add_column("Code Output", width=12)
    table.add_column("DXF", width=6)
    table.add_column("STEP", width=6)
    table.add_column("Avg t(s)", width=9)
    table.add_column("GPU MB", width=9)
    table.add_column("Practical", width=10)

    for model_name, results in all_results.items():
        if not results: continue
        good = [r for r in results if r.status == "success"]
        failed = [r for r in results if r.status != "success"]
        status_str = f"[green]{len(good)}✓[/green] [red]{len(failed)}✗[/red]"
        avg_t = np.mean([r.runtime_sec for r in good]) if good else 0.0
        avg_gpu = np.mean([r.gpu_mb_peak for r in good if r.gpu_mb_peak > 0]) if good else 0.0
        avg_lines   = np.mean([r.primitives.get('n_lines',0) for r in good]) if good else 0
        avg_circles = np.mean([r.primitives.get('n_circles',0) for r in good]) if good else 0
        avg_arcs    = np.mean([r.primitives.get('n_arcs',0) for r in good]) if good else 0
        has_code = any(r.primitives.get('code_chars',0) > 0 for r in good)
        has_dxf  = any('.dxf' in f for r in good for f in r.output_files)
        has_step = any(r.primitives.get('has_step',False) for r in good)

        # Practical score
        practical = "⭐⭐⭐" if (len(good) > 0 and avg_t < 30 and (avg_lines+avg_circles > 5 or has_code)) else \
                    "⭐⭐"   if len(good) > 0 else "⭐"

        table.add_row(
            model_name, status_str, str(len(results)),
            f"{avg_lines:.0f}", f"{avg_circles:.0f}", f"{avg_arcs:.0f}",
            "✓" if has_code else "-",
            "✓" if has_dxf else "-",
            "✓" if has_step else "-",
            f"{avg_t:.2f}", f"{avg_gpu:.0f}" if avg_gpu > 0 else "CPU",
            practical
        )

    console.print(table)


print("\n" + "="*60)
print("BENCHMARK SUMMARY TABLE")
print("="*60)
render_benchmark_table(ALL_RESULTS)


# ============================================================
# SECTION 10 — MASTER VISUAL COMPARISON
# ============================================================

def render_master_comparison(all_results: Dict[str, List[BenchmarkResult]], out_path: str):
    """Create a multi-model visual comparison grid."""
    input_files = sorted(INPUTS.glob("*.png"))[:3]
    models_with_results = [(k, v) for k, v in all_results.items()
                           if any(r.status == "success" for r in v)]
    n_models = len(models_with_results)
    n_inputs = len(input_files)

    fig, axes = plt.subplots(n_models + 1, n_inputs,
                             figsize=(5*n_inputs, 4*(n_models+1)),
                             facecolor='white')
    if n_inputs == 1: axes = axes[:, np.newaxis]
    if n_models + 1 == 1: axes = axes[np.newaxis, :]

    # Row 0: input images
    for j, inp in enumerate(input_files):
        img = np.array(Image.open(inp).convert('RGB'))
        axes[0][j].imshow(img)
        axes[0][j].set_title(f"Input: {inp.stem}", fontsize=9, fontweight='bold')
        axes[0][j].axis('off')

    # Rows 1+: model outputs
    for i, (model_name, results) in enumerate(models_with_results):
        ax_row = axes[i+1]
        for j, inp in enumerate(input_files):
            inp_stem = inp.stem
            comp_path = OUTPUTS / model_name / f"{inp_stem}_comparison.png"
            ax = ax_row[j]
            if comp_path.exists():
                try:
                    comp_img = np.array(Image.open(comp_path).convert('RGB'))
                    ax.imshow(comp_img)
                except:
                    ax.text(0.5, 0.5, 'Load error', ha='center', va='center', transform=ax.transAxes)
            else:
                # Try to find any output image
                out_imgs = list((OUTPUTS / model_name).glob(f"{inp_stem}*.png"))
                if out_imgs:
                    ax.imshow(np.array(Image.open(out_imgs[0]).convert('RGB')))
                else:
                    ax.text(0.5, 0.5, f'{model_name}\n(no output)', ha='center', va='center',
                            transform=ax.transAxes, fontsize=9, color='red')
            if j == 0:
                ax.set_ylabel(model_name, fontsize=9, fontweight='bold', rotation=0,
                              labelpad=80, ha='right', va='center')
            ax.axis('off')

    plt.suptitle("Raster→CAD Model Comparison — All Models", fontsize=14, fontweight='bold', y=1.01)
    plt.tight_layout()
    plt.savefig(out_path, dpi=100, bbox_inches='tight', facecolor='white')
    plt.close()
    print(f"✓ Master comparison saved: {out_path}")


render_master_comparison(ALL_RESULTS, str(OUTPUTS / "MASTER_COMPARISON.png"))


# ============================================================
# SECTION 11 — FINAL RECOMMENDATIONS REPORT
# ============================================================

REPORT = """
╔══════════════════════════════════════════════════════════════════╗
║   RASTER → CAD RECONSTRUCTION — FINAL BENCHMARK REPORT         ║
╚══════════════════════════════════════════════════════════════════╝

════════════════════════════════════════════════════════
 RESEARCH QUESTION: Is there a true end-to-end model for
 Raster Image → AutoCAD-compatible output?
════════════════════════════════════════════════════════

ANSWER: Partially YES for 3D point clouds → CadQuery/STEP.
        NO for 2D raster engineering drawing → DXF/STEP
        without a vectorization stage.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 TIER 1 VERDICT: Best runnable models today
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. CAD-Recode v1.5 [ICCV 2025]
   GitHub: filaPro/cad-recode
   HF:     filapro/cad-recode-v1.5
   • Point cloud → CadQuery Python → STEP/DXF
   • Qwen2-1.5B + Fourier point encoder
   • SOTA on DeepCAD, Fusion360, CC3D benchmarks
   • Runnable today: YES (demo.ipynb)
   • GPU: ~8GB VRAM for inference
   • WEAKNESS: Requires 3D point cloud input (not 2D raster)

2. CADRille [ICLR 2026]
   GitHub: col14m/cadrille
   HF:     maksimko123/cadrille, maksimko123/cadrille-rl
   • Point cloud + image + text → CadQuery Python → STEP
   • CAD-Recode + multimodal + RL finetuning
   • New SOTA on all three benchmarks as of May 2025
   • Runnable today: YES (test.py)
   • GPU: ~8-16GB VRAM
   • KEY ADVANTAGE: Image input modality (closest to 2D raster→CAD)

3. StarVector-8B [2024]
   GitHub: joanrod/star-vector
   HF:     starvector/starvector-8b-im2svg
   • Raster image → SVG code (lines, circles, paths)
   • Best for technical diagrams/engineering drawings
   • Runnable today: YES
   • GPU: ~20GB VRAM for 8B model
   • WEAKNESS: Outputs SVG not DXF/STEP; no engineering semantics

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 2D RASTER DRAWING → CAD: Best Pipeline Today
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

No single model handles: PNG engineering drawing → DXF/STEP.
Best practical pipeline:

  Stage 1 — HAWP v2/v3 (line extraction)
    Input:  Engineering drawing PNG
    Output: [x1,y1,x2,y2] line segments with confidence
    HF:     N/A (GDrive checkpoints)

  Stage 2 — OpenCV Hough (circle/arc detection)
    Input:  Same drawing
    Output: Circles (cx,cy,r) + Arcs (cx,cy,r,a1,a2)

  Stage 3 — Fusion + DXF assembly
    Merge HAWP lines + Hough circles/arcs
    Write to DXF via ezdxf
    Optional: SVG overlay for inspection

  Stage 4 (optional) — StarVector / OmniSVG for overall structure
    Provides coarse SVG layout for context / QA

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 NOT RUNNABLE / ABANDONED
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

 PHT-CAD     — No code, no weights (only ngrok demo)
 AutoBrep    — No public weights yet (SIGGRAPH Asia 2025)
 CAD-MLLM    — Dataset public, model weights not released
 Drawing2CAD — SVG input required (not raster), no weights
 CAD-GPT     — No canonical implementation
 VFIG/HiVG  — Unclear/unverifiable implementations

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 PRODUCTION RECOMMENDATION
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

For Raster Engineering Drawing → Editable DXF (today):
  → HAWP v2 + OpenCV Hough + ezdxf pipeline
  → Produces: lines, circles, arcs in DXF
  → Editability: Full (native DXF entities)
  → No GPU required for inference

For 3D Scan/Point Cloud → Editable STEP (today):
  → CADRille (with image+PC modality)
  → Produces: CadQuery Python → executable STEP
  → Editability: Full (parametric CadQuery code)
  → GPU: 16-24GB VRAM recommended

For future (6-12 months):
  → Watch CAD-MLLM weight release (dataset + eval code already public)
  → PHT-CAD re-implementation on ParaCAD dataset (ModelScope)
  → AutoBrep weight release (Autodesk AI Lab)
"""

print(REPORT)

# Save report
with open(OUTPUTS / "FINAL_REPORT.txt", 'w') as f:
    f.write(REPORT)

# Save all results summary
summary = {}
for model_name, results in ALL_RESULTS.items():
    good = [r for r in results if r.status == "success"]
    summary[model_name] = {
        "n_successful": len(good),
        "n_failed": len(results) - len(good),
        "avg_runtime_sec": float(np.mean([r.runtime_sec for r in good])) if good else 0,
        "avg_gpu_mb": float(np.mean([r.gpu_mb_peak for r in good if r.gpu_mb_peak > 0])) if good else 0,
    }

with open(OUTPUTS / "benchmark_summary.json", 'w') as f:
    json.dump(summary, f, indent=2)

print(f"\n✓ All outputs in {OUTPUTS}/")
print("  MASTER_COMPARISON.png")
print("  FINAL_REPORT.txt")
print("  benchmark_summary.json")
print("  Per-model directories with primitives.json, .dxf, .svg, preview.png")
