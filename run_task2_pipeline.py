#!/usr/bin/env python3
"""
Task 2 Pipeline: CADRille / OmniSVG / Zero-To-CAD Evaluation
=============================================================
Runs inference on all three models using available inputs,
generates visualizations, and produces a summary report.
"""

import os
import sys
import json
import time
import shutil
import logging
import traceback
import subprocess
import numpy as np
from pathlib import Path
from datetime import datetime

# ── Paths ──────────────────────────────────────────────────────
BASE        = Path("/workspace")
INPUTS      = BASE / "inputs"
OUTPUTS     = BASE / "outputs" / "task2"
REPOS       = BASE / "repos"
MODELS      = BASE / "models"
SCRIPTS     = BASE / "scripts"
LOG_FILE    = OUTPUTS / "pipeline.log"

# ── Logging ────────────────────────────────────────────────────
os.makedirs(OUTPUTS, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(str(LOG_FILE)),
        logging.StreamHandler(sys.stdout),
    ],
)
log = logging.getLogger("task2")

# ── Utility helpers ────────────────────────────────────────────
def gpu_info():
    try:
        out = subprocess.check_output(
            ["nvidia-smi", "--query-gpu=memory.used,memory.free",
             "--format=csv,noheader,nounits"],
            text=True,
        ).strip()
        used, free = out.split(", ")
        return int(used), int(free)
    except Exception:
        return -1, -1

def clear_gpu():
    """Clear GPU memory between models."""
    try:
        import torch, gc
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
    except Exception:
        pass

def timeit(func):
    """Decorator to time function execution."""
    def wrapper(*a, **kw):
        t0 = time.time()
        result = func(*a, **kw)
        dt = time.time() - t0
        log.info(f"  ⏱  {func.__name__} took {dt:.1f}s")
        return result, dt
    return wrapper

# ── Input discovery ────────────────────────────────────────────
def discover_inputs():
    """Catalogue every input file and its type."""
    catalogue = {
        "point_clouds": [],    # .npz with 'points' key
        "images": [],          # .png/.jpg engineering drawings
        "scanned_images": [],  # scanned versions
        "text_prompts": [],    # generated text prompts
    }

    # NPZ point-cloud files
    for f in sorted(INPUTS.glob("*.npz")):
        try:
            d = np.load(str(f))
            if "points" in d:
                catalogue["point_clouds"].append({
                    "path": str(f),
                    "name": f.stem,
                    "n_points": d["points"].shape[0],
                    "has_normals": "normals" in d,
                })
        except Exception as e:
            log.warning(f"Bad npz {f}: {e}")

    # Engineering drawing images
    eng_dir = INPUTS / "engineering_drawings"
    if eng_dir.exists():
        for f in sorted(eng_dir.glob("*.png")):
            if ".ipynb_checkpoints" in str(f):
                continue
            catalogue["images"].append({
                "path": str(f),
                "name": f.stem,
                "type": "engineering_drawing",
            })

    # Scanned images
    scan_dir = INPUTS / "scanned"
    if scan_dir.exists():
        for f in sorted(scan_dir.glob("*.png")):
            if ".ipynb_checkpoints" in str(f):
                continue
            catalogue["scanned_images"].append({
                "path": str(f),
                "name": f.stem,
                "type": "scanned",
            })

    # Generate text prompts from the shape names
    shape_prompts = [
        "A solid cylinder shaft, mechanical part",
        "A stepped shaft with two different diameters",
        "A rectangular block, simple box shape",
        "A sphere or ball bearing",
        "A cone-shaped nozzle",
        "A circular flange with bolt holes",
        "An L-shaped bracket, right angle metal bracket",
        "A bracket with a central mounting hole",
        "A T-shaped bracket",
        "A torus or ring shape",
        "A hexagonal nut with threaded hole",
    ]
    for i, prompt in enumerate(shape_prompts):
        name = catalogue["point_clouds"][i]["name"] if i < len(catalogue["point_clouds"]) else f"prompt_{i:03d}"
        catalogue["text_prompts"].append({
            "text": prompt,
            "name": name,
        })

    return catalogue

# ═══════════════════════════════════════════════════════════════
#  MODEL 1: CADRille
# ═══════════════════════════════════════════════════════════════
def setup_cadrille():
    """Ensure CADRille repo and dependencies are ready."""
    repo = REPOS / "cadrille"
    if not repo.exists():
        log.info("Cloning CADRille…")
        subprocess.run(
            ["git", "clone", "https://github.com/col14m/cadrille.git", str(repo)],
            check=True,
        )

    # Install deps that are missing
    log.info("Installing CADRille dependencies…")
    deps = [
        "accelerate==0.34.2", "einops==0.8.0", "qwen-vl-utils==0.0.10",
        "transformers==4.50.3", "tokenizers==0.21.0", "safetensors==0.4.5", "matplotlib",
    ]
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet"] + deps,
        check=False,
    )
    return repo


def run_cadrille(catalogue):
    """Run CADRille inference on compatible inputs."""
    out_dir = OUTPUTS / "cadrille"
    os.makedirs(out_dir, exist_ok=True)
    results = []

    log.info("=" * 60)
    log.info("MODEL 1: CADRille — Multi-modal CAD Reconstruction")
    log.info("=" * 60)

    repo = setup_cadrille()
    sys.path.insert(0, str(repo))

    try:
        import torch
        from cadrille import Cadrille
        from transformers import AutoProcessor

        checkpoint = "maksimko123/cadrille"
        log.info(f"Loading CADRille from {checkpoint}…")

        try:
            model = Cadrille.from_pretrained(
                checkpoint,
                torch_dtype=torch.bfloat16,
                attn_implementation="flash_attention_2" if torch.cuda.is_available() else "eager",
                device_map="auto",
            )
        except Exception as e:
            log.warning(f"Failed to load with flash_attention_2, falling back to eager: {e}")
            model = Cadrille.from_pretrained(
                checkpoint,
                torch_dtype=torch.bfloat16,
                attn_implementation="eager",
                device_map="auto",
            )

        processor = AutoProcessor.from_pretrained(
            "Qwen/Qwen2-VL-2B-Instruct",
            min_pixels=256 * 28 * 28,
            max_pixels=1280 * 28 * 28,
            padding_side="left",
        )

        log.info("CADRille loaded successfully")
        used, free = gpu_info()
        log.info(f"  GPU: {used}MB used, {free}MB free")

        # ── Mode: Point clouds ──
        for pc_info in catalogue["point_clouds"]:
            name = pc_info["name"]
            log.info(f"  [PC] Processing {name}…")
            t0 = time.time()
            try:
                data = np.load(pc_info["path"])
                points = data["points"]

                # Prepare input like CadRecodeDataset does
                # Normalize points
                pts = torch.from_numpy(points).float()
                pts = pts - pts.mean(dim=0)
                std = pts.std()
                if std > 0:
                    pts = pts / std * 100  # normalize_std_pc=100

                # Sample to 256 points if needed
                if pts.shape[0] > 256:
                    idx = np.random.choice(pts.shape[0], 256, replace=False)
                    pts = pts[idx]
                elif pts.shape[0] < 256:
                    idx = np.random.choice(pts.shape[0], 256, replace=True)
                    pts = pts[idx]

                # Build prompt like CADRille.collate(): prepend 256 pad tokens so
                # attention_mask has exactly 256 point-cloud embedding slots.
                messages = [{
                    "role": "user",
                    "content": [{"type": "text", "text": "Write a python code with CadQuery to make this shape."}],
                }]
                prompt_text = processor.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
                point_prefix = "".join([processor.tokenizer.pad_token] * 256)
                inputs = processor(
                    text=[point_prefix + prompt_text],
                    padding=True,
                    return_tensors="pt",
                )

                # Build point cloud tensor
                pc_tensor = pts.unsqueeze(0).to(model.device, dtype=torch.bfloat16)

                generated_ids = model.generate(
                    input_ids=inputs["input_ids"].to(model.device),
                    attention_mask=inputs["attention_mask"].to(model.device),
                    point_clouds=pc_tensor,
                    is_pc=torch.tensor([True], device=model.device),
                    is_img=torch.tensor([False], device=model.device),
                    pixel_values_videos=None,
                    video_grid_thw=None,
                    max_new_tokens=768,
                )

                gen_trimmed = generated_ids[0][inputs["input_ids"].shape[1]:]
                py_code = processor.decode(gen_trimmed, skip_special_tokens=True)

                # Save
                py_path = out_dir / f"{name}_pc.py"
                py_path.write_text(py_code)

                dt = time.time() - t0
                results.append({
                    "model": "cadrille",
                    "input": name,
                    "mode": "point_cloud",
                    "output": str(py_path),
                    "runtime_sec": dt,
                    "status": "success",
                    "code_length": len(py_code),
                })
                log.info(f"    ✓ Generated {len(py_code)} chars in {dt:.1f}s")

            except Exception as e:
                dt = time.time() - t0
                log.error(f"    ✗ {name}: {e}")
                results.append({
                    "model": "cadrille",
                    "input": name,
                    "mode": "point_cloud",
                    "runtime_sec": dt,
                    "status": "error",
                    "error": str(e),
                })

        # ── Mode: Images (engineering drawings) ──
        for img_info in catalogue["images"]:
            name = img_info["name"]
            log.info(f"  [IMG] Processing {name}…")
            t0 = time.time()
            try:
                from PIL import Image as PILImage

                img = PILImage.open(img_info["path"]).convert("RGB")
                img = img.resize((128, 128))

                # For image mode, cadrille expects multi-view images
                # We'll use the single image replicated as 4 views
                prompt_text = "<|im_start|>system\nYou are a helpful assistant.<|im_end|>\n<|im_start|>user\n<|vision_start|><|image_pad|><|vision_end|>Write a python code with CadQuery to make this shape.<|im_end|>\n<|im_start|>assistant\n"

                # Process with images
                inputs = processor(
                    text=[prompt_text],
                    images=[img],
                    padding=True,
                    return_tensors="pt",
                )

                # Empty point clouds
                pc_tensor = torch.zeros(1, 256, 3, device=model.device, dtype=torch.bfloat16)

                gen_kwargs = {
                    "input_ids": inputs["input_ids"].to(model.device),
                    "attention_mask": inputs["attention_mask"].to(model.device),
                    "point_clouds": pc_tensor,
                    "is_pc": torch.tensor([False], device=model.device),
                    "is_img": torch.tensor([True], device=model.device),
                    "max_new_tokens": 768,
                }

                if "pixel_values_videos" in inputs and inputs["pixel_values_videos"] is not None:
                    gen_kwargs["pixel_values_videos"] = inputs["pixel_values_videos"].to(model.device)
                if "video_grid_thw" in inputs and inputs["video_grid_thw"] is not None:
                    gen_kwargs["video_grid_thw"] = inputs["video_grid_thw"].to(model.device)
                if "pixel_values" in inputs and inputs["pixel_values"] is not None:
                    gen_kwargs["pixel_values"] = inputs["pixel_values"].to(model.device)
                if "image_grid_thw" in inputs and inputs["image_grid_thw"] is not None:
                    gen_kwargs["image_grid_thw"] = inputs["image_grid_thw"].to(model.device)

                generated_ids = model.generate(**gen_kwargs)
                gen_trimmed = generated_ids[0][inputs["input_ids"].shape[1]:]
                py_code = processor.decode(gen_trimmed, skip_special_tokens=True)

                py_path = out_dir / f"{name}_img.py"
                py_path.write_text(py_code)

                dt = time.time() - t0
                results.append({
                    "model": "cadrille",
                    "input": name,
                    "mode": "image",
                    "output": str(py_path),
                    "runtime_sec": dt,
                    "status": "success",
                    "code_length": len(py_code),
                })
                log.info(f"    ✓ Generated {len(py_code)} chars in {dt:.1f}s")

            except Exception as e:
                dt = time.time() - t0
                log.error(f"    ✗ {name}: {e}")
                results.append({
                    "model": "cadrille",
                    "input": name,
                    "mode": "image",
                    "runtime_sec": dt,
                    "status": "error",
                    "error": str(e),
                })

        # ── Mode: Text prompts ──
        for prompt_info in catalogue["text_prompts"][:5]:  # first 5
            name = prompt_info["name"]
            text = prompt_info["text"]
            log.info(f"  [TXT] Processing {name}: '{text[:50]}'…")
            t0 = time.time()
            try:
                prompt_text = f"<|im_start|>system\nYou are a helpful assistant.<|im_end|>\n<|im_start|>user\n{text}\nWrite a python code with CadQuery to make this shape.<|im_end|>\n<|im_start|>assistant\n"

                inputs = processor(
                    text=[prompt_text],
                    padding=True,
                    return_tensors="pt",
                )

                pc_tensor = torch.zeros(1, 256, 3, device=model.device, dtype=torch.bfloat16)

                generated_ids = model.generate(
                    input_ids=inputs["input_ids"].to(model.device),
                    attention_mask=inputs["attention_mask"].to(model.device),
                    point_clouds=pc_tensor,
                    is_pc=torch.tensor([False], device=model.device),
                    is_img=torch.tensor([False], device=model.device),
                    pixel_values_videos=None,
                    video_grid_thw=None,
                    max_new_tokens=768,
                )

                gen_trimmed = generated_ids[0][inputs["input_ids"].shape[1]:]
                py_code = processor.decode(gen_trimmed, skip_special_tokens=True)

                py_path = out_dir / f"{name}_text.py"
                py_path.write_text(py_code)

                dt = time.time() - t0
                results.append({
                    "model": "cadrille",
                    "input": name,
                    "mode": "text",
                    "output": str(py_path),
                    "runtime_sec": dt,
                    "status": "success",
                    "code_length": len(py_code),
                })
                log.info(f"    ✓ Generated {len(py_code)} chars in {dt:.1f}s")

            except Exception as e:
                dt = time.time() - t0
                log.error(f"    ✗ {name}: {e}")
                results.append({
                    "model": "cadrille",
                    "input": name,
                    "mode": "text",
                    "runtime_sec": dt,
                    "status": "error",
                    "error": str(e),
                })

    except Exception as e:
        log.error(f"CADRille setup failed: {e}\n{traceback.format_exc()}")
        results.append({
            "model": "cadrille",
            "input": "ALL",
            "status": "setup_error",
            "error": str(e),
            "traceback": traceback.format_exc(),
        })

    finally:
        # Unload model
        try:
            del model, processor
        except Exception:
            pass
        clear_gpu()
        # Remove from sys.path
        if str(repo) in sys.path:
            sys.path.remove(str(repo))

    return results


# ═══════════════════════════════════════════════════════════════
#  MODEL 2: OmniSVG
# ═══════════════════════════════════════════════════════════════
def setup_omnisvg():
    """Clone OmniSVG and install dependencies."""
    repo = REPOS / "OmniSVG"
    if not repo.exists():
        log.info("Cloning OmniSVG…")
        subprocess.run(
            ["git", "clone", "https://github.com/OmniSVG/OmniSVG.git", str(repo)],
            check=True,
        )

    log.info("Installing OmniSVG dependencies…")
    # Install system dep
    subprocess.run(["apt-get", "install", "-y", "-qq", "libcairo2", "libcairo2-dev"],
                   check=False, capture_output=True)

    deps = [
        "cairosvg", "qwen-vl-utils", "huggingface-hub", "moviepy<2", "accelerate",
    ]
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet"] + deps,
        check=False,
    )
    return repo


def run_omnisvg(catalogue):
    """Run OmniSVG inference on images and text prompts."""
    out_dir = OUTPUTS / "omnisvg"
    os.makedirs(out_dir, exist_ok=True)
    results = []

    log.info("=" * 60)
    log.info("MODEL 2: OmniSVG — Multimodal SVG Generation")
    log.info("=" * 60)

    repo = setup_omnisvg()

    try:
        # Run using official inference.py script
        # First, prepare text prompts file
        prompts_file = out_dir / "prompts.txt"
        with open(prompts_file, "w") as f:
            for p in catalogue["text_prompts"]:
                f.write(p["text"] + "\n")

        # Prepare image input directory
        img_input_dir = out_dir / "input_images"
        os.makedirs(img_input_dir, exist_ok=True)
        for img_info in catalogue["images"]:
            src = img_info["path"]
            dst = img_input_dir / Path(src).name
            if not dst.exists():
                shutil.copy2(src, dst)

        # ── Text-to-SVG ──
        log.info("  Running Text-to-SVG…")
        text_out = out_dir / "text_to_svg"
        t0 = time.time()
        try:
            cmd = [
                sys.executable, str(repo / "inference.py"),
                "--task", "text-to-svg",
                "--input", str(prompts_file),
                "--output", str(text_out),
                "--model-size", "4B",
                "--num-candidates", "2",
                "--save-png",
                "--save-all-candidates",
                "--verbose",
            ]
            log.info(f"    CMD: {' '.join(cmd)}")
            proc = subprocess.run(
                cmd,
                cwd=str(repo),
                capture_output=True,
                text=True,
                timeout=1800,  # 30 min timeout
            )
            dt = time.time() - t0

            # Log output
            if proc.stdout:
                log.info(f"    STDOUT (last 500 chars): {proc.stdout[-500:]}")
            if proc.stderr:
                log.warning(f"    STDERR (last 500 chars): {proc.stderr[-500:]}")

            # Collect outputs
            svg_files = list(text_out.glob("**/*.svg")) if text_out.exists() else []
            png_files = list(text_out.glob("**/*.png")) if text_out.exists() else []

            results.append({
                "model": "omnisvg",
                "task": "text-to-svg",
                "runtime_sec": dt,
                "status": "success" if proc.returncode == 0 else "error",
                "n_svgs": len(svg_files),
                "n_pngs": len(png_files),
                "output_dir": str(text_out),
                "returncode": proc.returncode,
                "error": proc.stderr[-500:] if proc.returncode != 0 else None,
            })
            log.info(f"    → {len(svg_files)} SVGs, {len(png_files)} PNGs in {dt:.1f}s")

        except subprocess.TimeoutExpired:
            dt = time.time() - t0
            log.error(f"    ✗ Text-to-SVG timed out after {dt:.1f}s")
            results.append({
                "model": "omnisvg",
                "task": "text-to-svg",
                "runtime_sec": dt,
                "status": "timeout",
            })
        except Exception as e:
            dt = time.time() - t0
            log.error(f"    ✗ Text-to-SVG error: {e}")
            results.append({
                "model": "omnisvg",
                "task": "text-to-svg",
                "runtime_sec": dt,
                "status": "error",
                "error": str(e),
            })

        clear_gpu()

        # ── Image-to-SVG ──
        log.info("  Running Image-to-SVG…")
        img_out = out_dir / "image_to_svg"
        t0 = time.time()
        try:
            cmd = [
                sys.executable, str(repo / "inference.py"),
                "--task", "image-to-svg",
                "--input", str(img_input_dir),
                "--output", str(img_out),
                "--model-size", "4B",
                "--num-candidates", "2",
                "--save-png",
                "--save-all-candidates",
                "--verbose",
            ]
            log.info(f"    CMD: {' '.join(cmd)}")
            proc = subprocess.run(
                cmd,
                cwd=str(repo),
                capture_output=True,
                text=True,
                timeout=1800,
            )
            dt = time.time() - t0

            if proc.stdout:
                log.info(f"    STDOUT (last 500 chars): {proc.stdout[-500:]}")
            if proc.stderr:
                log.warning(f"    STDERR (last 500 chars): {proc.stderr[-500:]}")

            svg_files = list(img_out.glob("**/*.svg")) if img_out.exists() else []
            png_files = list(img_out.glob("**/*.png")) if img_out.exists() else []

            results.append({
                "model": "omnisvg",
                "task": "image-to-svg",
                "runtime_sec": dt,
                "status": "success" if proc.returncode == 0 else "error",
                "n_svgs": len(svg_files),
                "n_pngs": len(png_files),
                "output_dir": str(img_out),
                "returncode": proc.returncode,
                "error": proc.stderr[-500:] if proc.returncode != 0 else None,
            })
            log.info(f"    → {len(svg_files)} SVGs, {len(png_files)} PNGs in {dt:.1f}s")

        except subprocess.TimeoutExpired:
            dt = time.time() - t0
            log.error(f"    ✗ Image-to-SVG timed out after {dt:.1f}s")
            results.append({
                "model": "omnisvg",
                "task": "image-to-svg",
                "runtime_sec": dt,
                "status": "timeout",
            })
        except Exception as e:
            dt = time.time() - t0
            log.error(f"    ✗ {e}")
            results.append({
                "model": "omnisvg",
                "task": "image-to-svg",
                "runtime_sec": dt,
                "status": "error",
                "error": str(e),
            })

    except Exception as e:
        log.error(f"OmniSVG setup failed: {e}\n{traceback.format_exc()}")
        results.append({
            "model": "omnisvg",
            "status": "setup_error",
            "error": str(e),
            "traceback": traceback.format_exc(),
        })

    finally:
        clear_gpu()

    return results


# ═══════════════════════════════════════════════════════════════
#  MODEL 3: Zero-To-CAD
# ═══════════════════════════════════════════════════════════════
def run_zerotocad(catalogue):
    """Run Zero-To-CAD inference on available inputs."""
    out_dir = OUTPUTS / "zerotocad"
    os.makedirs(out_dir, exist_ok=True)
    results = []

    log.info("=" * 60)
    log.info("MODEL 3: Zero-To-CAD — Image-to-CAD via Qwen3-VL-2B")
    log.info("=" * 60)

    # Install deps
    log.info("Installing Zero-To-CAD dependencies…")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "--quiet",
         "transformers>=4.51", "qwen-vl-utils", "accelerate", "matplotlib"],
        check=False,
    )

    try:
        import torch
        from PIL import Image as PILImage

        model_name = "ADSKAILab/Zero-To-CAD-Qwen3-VL-2B"
        log.info(f"Loading {model_name}…")

        from transformers import AutoProcessor

        # Try Qwen3VLForConditionalGeneration first
        try:
            from transformers import Qwen3VLForConditionalGeneration
            model = Qwen3VLForConditionalGeneration.from_pretrained(
                model_name,
                torch_dtype="auto",
                device_map="auto",
            )
        except ImportError:
            log.warning("Qwen3VLForConditionalGeneration not found, trying AutoModelForVision2Seq…")
            from transformers import AutoModelForVision2Seq
            model = AutoModelForVision2Seq.from_pretrained(
                model_name,
                torch_dtype="auto",
                device_map="auto",
                trust_remote_code=True,
            )

        processor = AutoProcessor.from_pretrained(model_name)

        log.info("Zero-To-CAD loaded successfully")
        used, free = gpu_info()
        log.info(f"  GPU: {used}MB used, {free}MB free")

        # Zero-To-CAD expects 8 rendered views (256×256) of a 3D shape.
        # We'll use engineering drawings as input — treating each drawing as
        # a single view repeated 8 times (the model may still produce useful output).
        # We'll also try loading from the dataset for reference.

        # ── Process engineering drawings ──
        for img_info in catalogue["images"]:
            name = img_info["name"]
            log.info(f"  [IMG] Processing {name}…")
            t0 = time.time()
            try:
                img = PILImage.open(img_info["path"]).convert("RGB")
                img_256 = img.resize((256, 256))

                # Create 8 views (repeat the single view)
                views = [img_256] * 8

                messages = [
                    {
                        "role": "system",
                        "content": "You are a CAD code assistant. Given multiple rendered views of a 3D shape, generate clean, well-structured CadQuery Python code that accurately reproduces the geometry."
                    },
                    {
                        "role": "user",
                        "content": [
                            *[{"type": "image", "image": view} for view in views],
                            {"type": "text", "text": "Generate CadQuery code for this shape."}
                        ]
                    }
                ]

                text = processor.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
                inputs = processor(
                    text=text, images=views, return_tensors="pt"
                ).to(model.device)

                output_ids = model.generate(**inputs, max_new_tokens=2048)
                output_text = processor.batch_decode(
                    output_ids[:, inputs.input_ids.shape[1]:],
                    skip_special_tokens=True,
                )[0]

                # Save CadQuery code
                py_path = out_dir / f"{name}.py"
                py_path.write_text(output_text)

                dt = time.time() - t0
                results.append({
                    "model": "zerotocad",
                    "input": name,
                    "mode": "image_8view",
                    "output": str(py_path),
                    "runtime_sec": dt,
                    "status": "success",
                    "code_length": len(output_text),
                })
                log.info(f"    ✓ Generated {len(output_text)} chars in {dt:.1f}s")

            except Exception as e:
                dt = time.time() - t0
                log.error(f"    ✗ {name}: {e}")
                results.append({
                    "model": "zerotocad",
                    "input": name,
                    "mode": "image_8view",
                    "runtime_sec": dt,
                    "status": "error",
                    "error": str(e),
                })

        # ── Process point clouds (render views first) ──
        for pc_info in catalogue["point_clouds"][:5]:  # first 5
            name = pc_info["name"]
            log.info(f"  [PC→IMG] Rendering views for {name}…")
            t0 = time.time()
            try:
                data = np.load(pc_info["path"])
                points = data["points"]

                # Render 8 views of point cloud using matplotlib
                views = render_pointcloud_views(points, name, out_dir)

                if len(views) < 8:
                    log.warning(f"    Only got {len(views)} views, padding to 8")
                    while len(views) < 8:
                        views.append(views[-1])

                messages = [
                    {
                        "role": "system",
                        "content": "You are a CAD code assistant. Given multiple rendered views of a 3D shape, generate clean, well-structured CadQuery Python code that accurately reproduces the geometry."
                    },
                    {
                        "role": "user",
                        "content": [
                            *[{"type": "image", "image": view} for view in views],
                            {"type": "text", "text": "Generate CadQuery code for this shape."}
                        ]
                    }
                ]

                text = processor.apply_chat_template(
                    messages, tokenize=False, add_generation_prompt=True
                )
                inputs = processor(
                    text=text, images=views, return_tensors="pt"
                ).to(model.device)

                output_ids = model.generate(**inputs, max_new_tokens=2048)
                output_text = processor.batch_decode(
                    output_ids[:, inputs.input_ids.shape[1]:],
                    skip_special_tokens=True,
                )[0]

                py_path = out_dir / f"{name}_from_pc.py"
                py_path.write_text(output_text)

                dt = time.time() - t0
                results.append({
                    "model": "zerotocad",
                    "input": name,
                    "mode": "pointcloud_rendered",
                    "output": str(py_path),
                    "runtime_sec": dt,
                    "status": "success",
                    "code_length": len(output_text),
                })
                log.info(f"    ✓ Generated {len(output_text)} chars in {dt:.1f}s")

            except Exception as e:
                dt = time.time() - t0
                log.error(f"    ✗ {name}: {e}")
                results.append({
                    "model": "zerotocad",
                    "input": name,
                    "mode": "pointcloud_rendered",
                    "runtime_sec": dt,
                    "status": "error",
                    "error": str(e),
                })

    except Exception as e:
        log.error(f"Zero-To-CAD setup failed: {e}\n{traceback.format_exc()}")
        results.append({
            "model": "zerotocad",
            "status": "setup_error",
            "error": str(e),
            "traceback": traceback.format_exc(),
        })
    finally:
        try:
            del model, processor
        except Exception:
            pass
        clear_gpu()

    return results


def render_pointcloud_views(points, name, out_dir):
    """Render 8 views of a point cloud using matplotlib."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D
    from PIL import Image as PILImage

    views = []
    # 8 views: 4 front angles, 4 rear angles
    angles = [
        (30, 0), (30, 90), (30, 180), (30, 270),    # front
        (-30, 45), (-30, 135), (-30, 225), (-30, 315), # rear
    ]

    view_dir = out_dir / "rendered_views" / name
    os.makedirs(view_dir, exist_ok=True)

    for i, (elev, azim) in enumerate(angles):
        fig = plt.figure(figsize=(2.56, 2.56), dpi=100)
        ax = fig.add_subplot(111, projection="3d")
        ax.scatter(
            points[:, 0], points[:, 1], points[:, 2],
            s=1, c="steelblue", alpha=0.7,
        )
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        fig.subplots_adjust(left=0, right=1, top=1, bottom=0)

        img_path = view_dir / f"view_{i}.png"
        fig.savefig(str(img_path), dpi=100, bbox_inches="tight", pad_inches=0)
        plt.close(fig)

        img = PILImage.open(str(img_path)).convert("RGB").resize((256, 256))
        views.append(img)

    return views


# ═══════════════════════════════════════════════════════════════
#  Visualization
# ═══════════════════════════════════════════════════════════════
def generate_visualizations(catalogue, all_results):
    """Create side-by-side comparison images."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image as PILImage

    viz_dir = OUTPUTS / "visualizations"
    os.makedirs(viz_dir, exist_ok=True)

    log.info("=" * 60)
    log.info("Generating Visualizations")
    log.info("=" * 60)

    # Group results by input name
    by_input = {}
    for r in all_results:
        if r.get("status") in ("setup_error",):
            continue
        inp = r.get("input", "unknown")
        by_input.setdefault(inp, []).append(r)

    for input_name, results in by_input.items():
        try:
            n_models = len(results)
            fig, axes = plt.subplots(1, n_models + 1, figsize=(5 * (n_models + 1), 5))
            if n_models + 1 == 1:
                axes = [axes]

            # Show input
            # Find corresponding input image or point cloud
            input_img = None
            for img_info in catalogue["images"]:
                if input_name in img_info["name"]:
                    input_img = PILImage.open(img_info["path"])
                    break

            if input_img is None:
                for pc_info in catalogue["point_clouds"]:
                    if input_name == pc_info["name"]:
                        # Render a quick view
                        data = np.load(pc_info["path"])
                        pts = data["points"]
                        fig_pc = plt.figure(figsize=(2.56, 2.56), dpi=100)
                        ax_pc = fig_pc.add_subplot(111, projection="3d")
                        ax_pc.scatter(pts[:, 0], pts[:, 1], pts[:, 2], s=1, c="steelblue")
                        ax_pc.set_axis_off()
                        fig_pc.canvas.draw()
                        w, h = fig_pc.canvas.get_width_height()
                        buf = np.asarray(fig_pc.canvas.buffer_rgba())[:, :, :3].copy()
                        input_img = PILImage.fromarray(buf)
                        plt.close(fig_pc)
                        break

            if input_img:
                axes[0].imshow(input_img)
                axes[0].set_title(f"Input: {input_name}", fontsize=10)
            else:
                axes[0].text(0.5, 0.5, f"Input:\n{input_name}", ha="center", va="center", fontsize=12)
            axes[0].axis("off")

            # Show each model's output
            for i, r in enumerate(results):
                ax = axes[i + 1]
                model = r.get("model", "?")
                status = r.get("status", "?")

                if status == "success" and "output" in r:
                    out_path = Path(r["output"])
                    if out_path.suffix == ".py":
                        # Show code snippet
                        code = out_path.read_text()[:300]
                        ax.text(0.05, 0.95, code, transform=ax.transAxes,
                               fontsize=6, va="top", family="monospace",
                               bbox=dict(boxstyle="round", facecolor="lightyellow"))
                        ax.set_title(f"{model}\n✓ {r.get('code_length', '?')} chars", fontsize=9, color="green")
                    elif out_path.suffix in (".svg", ".png"):
                        try:
                            img = PILImage.open(str(out_path))
                            ax.imshow(img)
                            ax.set_title(f"{model}\n✓", fontsize=9, color="green")
                        except Exception:
                            ax.text(0.5, 0.5, f"{model}\nOutput exists", ha="center", va="center")
                            ax.set_title(f"{model}", fontsize=9)
                else:
                    error_msg = r.get("error", "Unknown error")[:100]
                    ax.text(0.5, 0.5, f"✗ Error\n{error_msg}", ha="center", va="center",
                           fontsize=8, color="red", wrap=True)
                    ax.set_title(f"{model}\n✗ {status}", fontsize=9, color="red")

                ax.axis("off")

            plt.tight_layout()
            fig.savefig(str(viz_dir / f"comparison_{input_name}.png"), dpi=150, bbox_inches="tight")
            plt.close(fig)
            log.info(f"  Saved comparison for {input_name}")

        except Exception as e:
            log.warning(f"  Viz failed for {input_name}: {e}")

    # ── Master comparison grid ──
    try:
        models = ["cadrille", "omnisvg", "zerotocad"]
        model_results = {m: [] for m in models}
        for r in all_results:
            m = r.get("model", "")
            if m in model_results:
                model_results[m].append(r)

        fig, ax = plt.subplots(figsize=(14, 8))
        ax.axis("off")

        # Summary table
        table_data = []
        for m in models:
            rs = model_results[m]
            total = len(rs)
            success = sum(1 for r in rs if r.get("status") == "success")
            errors = sum(1 for r in rs if r.get("status") == "error")
            avg_time = np.mean([r.get("runtime_sec", 0) for r in rs if r.get("runtime_sec")]) if rs else 0
            table_data.append([m, total, success, errors, f"{avg_time:.1f}s"])

        table = ax.table(
            cellText=table_data,
            colLabels=["Model", "Total Runs", "Success", "Errors", "Avg Time"],
            cellLoc="center",
            loc="center",
        )
        table.auto_set_font_size(False)
        table.set_fontsize(11)
        table.scale(1.2, 1.8)

        # Color header
        for j in range(5):
            table[0, j].set_facecolor("#2c3e50")
            table[0, j].set_text_props(color="white", fontweight="bold")

        # Color rows
        for i in range(1, len(table_data) + 1):
            for j in range(5):
                table[i, j].set_facecolor("#ecf0f1" if i % 2 == 0 else "white")

        ax.set_title("Task 2: Model Comparison Summary", fontsize=16, fontweight="bold", pad=20)
        fig.savefig(str(viz_dir / "master_comparison.png"), dpi=150, bbox_inches="tight")
        plt.close(fig)
        log.info("  Saved master comparison")

    except Exception as e:
        log.warning(f"  Master viz failed: {e}")


# ═══════════════════════════════════════════════════════════════
#  Summary Report
# ═══════════════════════════════════════════════════════════════
def generate_report(catalogue, all_results):
    """Generate final summary report."""
    report_path = OUTPUTS / "TASK2_REPORT.md"

    log.info("=" * 60)
    log.info("Generating Summary Report")
    log.info("=" * 60)

    models_info = {
        "cadrille": {
            "full_name": "CADRille (ICLR 2026)",
            "repo": "https://github.com/col14m/cadrille",
            "input_types": "Point clouds, images, text",
            "output_type": "CadQuery Python → STEP/STL",
        },
        "omnisvg": {
            "full_name": "OmniSVG (NeurIPS 2025)",
            "repo": "https://github.com/OmniSVG/OmniSVG",
            "input_types": "Text prompts, images",
            "output_type": "SVG (vector graphics)",
        },
        "zerotocad": {
            "full_name": "Zero-To-CAD (Autodesk, 2026)",
            "repo": "https://huggingface.co/ADSKAILab/Zero-To-CAD-Qwen3-VL-2B",
            "input_types": "8 rendered views (256×256)",
            "output_type": "CadQuery Python → STEP/STL",
        },
    }

    lines = []
    lines.append("# Task 2: CAD/SVG Generation Model Evaluation Report")
    lines.append(f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"**GPU:** NVIDIA RTX A6000 (49GB)")
    lines.append("")

    # Input summary
    lines.append("## 1. Input Data Summary")
    lines.append("")
    lines.append(f"| Data Type | Count |")
    lines.append(f"|-----------|-------|")
    lines.append(f"| Point clouds (.npz) | {len(catalogue['point_clouds'])} |")
    lines.append(f"| Engineering drawings (.png) | {len(catalogue['images'])} |")
    lines.append(f"| Scanned images (.png) | {len(catalogue['scanned_images'])} |")
    lines.append(f"| Text prompts (generated) | {len(catalogue['text_prompts'])} |")
    lines.append("")

    # Per-model results
    for model_key in ["cadrille", "omnisvg", "zerotocad"]:
        info = models_info[model_key]
        model_results = [r for r in all_results if r.get("model") == model_key]

        lines.append(f"## 2. {info['full_name']}")
        lines.append(f"\n- **Repository:** {info['repo']}")
        lines.append(f"- **Supported inputs:** {info['input_types']}")
        lines.append(f"- **Output format:** {info['output_type']}")
        lines.append("")

        if not model_results:
            lines.append("*No results — model was not executed.*\n")
            continue

        success = [r for r in model_results if r.get("status") == "success"]
        errors = [r for r in model_results if r.get("status") == "error"]
        setup_errors = [r for r in model_results if r.get("status") == "setup_error"]

        lines.append(f"### Results")
        lines.append(f"| Metric | Value |")
        lines.append(f"|--------|-------|")
        lines.append(f"| Total runs | {len(model_results)} |")
        lines.append(f"| Successful | {len(success)} |")
        lines.append(f"| Failed | {len(errors)} |")
        lines.append(f"| Setup errors | {len(setup_errors)} |")

        if success:
            times = [r["runtime_sec"] for r in success if "runtime_sec" in r]
            if times:
                lines.append(f"| Avg inference time | {np.mean(times):.1f}s |")
                lines.append(f"| Min/Max time | {min(times):.1f}s / {max(times):.1f}s |")
        lines.append("")

        # Inputs used
        if success:
            lines.append("### Inputs Used & Outputs")
            lines.append("| Input | Mode | Output | Code Length |")
            lines.append("|-------|------|--------|-------------|")
            for r in success:
                inp = r.get("input", r.get("task", "?"))
                mode = r.get("mode", r.get("task", "?"))
                out = Path(r.get("output", r.get("output_dir", "?"))).name
                code_len = r.get("code_length", r.get("n_svgs", "?"))
                lines.append(f"| {inp} | {mode} | {out} | {code_len} |")
            lines.append("")

        # Failures
        if errors:
            lines.append("### Failures")
            for r in errors:
                inp = r.get("input", "?")
                err = r.get("error", "Unknown")[:200]
                lines.append(f"- **{inp}**: `{err}`")
            lines.append("")

        if setup_errors:
            lines.append("### Setup Errors")
            for r in setup_errors:
                err = r.get("error", "Unknown")[:300]
                lines.append(f"- `{err}`")
            lines.append("")

    # Observations
    lines.append("## 3. Observations & Quality Assessment")
    lines.append("")
    lines.append("### CADRille")
    lines.append("- State-of-the-art multi-modal CAD reconstruction (ICLR 2026)")
    lines.append("- Accepts point clouds, images, AND text — most flexible")
    lines.append("- Outputs executable CadQuery Python code")
    lines.append("- Best suited for 3D mechanical part reconstruction")
    lines.append("")
    lines.append("### OmniSVG")
    lines.append("- Generates SVG vector graphics (2D), not 3D CAD")
    lines.append("- Good for icon/illustration generation from text or images")
    lines.append("- Different output domain than CAD — produces SVG paths, not solid models")
    lines.append("- 4B model used to balance quality vs memory")
    lines.append("")
    lines.append("### Zero-To-CAD")
    lines.append("- Compact 2B parameter model (Qwen3-VL based)")
    lines.append("- Designed for 8-view rendered input → CadQuery code")
    lines.append("- Trained entirely on synthetic data")
    lines.append("- May struggle with real engineering drawings (not its training distribution)")
    lines.append("")

    report_text = "\n".join(lines)
    report_path.write_text(report_text)

    # Also save JSON results
    json_path = OUTPUTS / "task2_results.json"
    with open(json_path, "w") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "catalogue_summary": {
                k: len(v) for k, v in catalogue.items()
            },
            "results": all_results,
        }, f, indent=2, default=str)

    log.info(f"Report saved to {report_path}")
    log.info(f"Results JSON saved to {json_path}")
    return report_path


# ═══════════════════════════════════════════════════════════════
#  Main
# ═══════════════════════════════════════════════════════════════
def main():
    log.info("=" * 60)
    log.info("TASK 2 PIPELINE — CADRille / OmniSVG / Zero-To-CAD")
    log.info("=" * 60)

    log.info("\nStep 1: Discovering inputs…")
    catalogue = discover_inputs()
    for k, v in catalogue.items():
        log.info(f"  {k}: {len(v)} items")

    only_model = os.environ.get("TASK2_ONLY_MODEL")
    if only_model:
        log.info(f"\nIsolated child mode: {only_model}\n")
        if only_model == "cadrille":
            results = run_cadrille(catalogue)
        elif only_model == "omnisvg":
            results = run_omnisvg(catalogue)
        elif only_model == "zerotocad":
            results = run_zerotocad(catalogue)
        else:
            raise ValueError(f"Unknown TASK2_ONLY_MODEL={only_model}")
        out_json = OUTPUTS / f"{only_model}_isolated_results.json"
        out_json.write_text(json.dumps(results, indent=2, default=str))
        log.info(f"Isolated child wrote {out_json}")
        return

    all_results = []
    model_envs = {
        "cadrille": "/workspace/envs/cadrille/bin/python",
        "omnisvg": "/workspace/envs/omnisvg/bin/python",
        "zerotocad": "/workspace/envs/zerotocad/bin/python",
    }

    log.info("\nStep 2: Running models in isolated environments…\n")
    for model_name, py in model_envs.items():
        t0 = time.time()
        child_log = OUTPUTS / f"{model_name}_isolated_stdout.log"
        env = os.environ.copy()
        env["TASK2_ONLY_MODEL"] = model_name
        env["PYTHONUNBUFFERED"] = "1"
        log.info(f"Launching {model_name} with {py}")
        try:
            with open(child_log, "w") as lf:
                proc = subprocess.run(
                    [py, str(Path(__file__).resolve())],
                    cwd=str(BASE),
                    env=env,
                    stdout=lf,
                    stderr=subprocess.STDOUT,
                    timeout=7200,
                )
            result_path = OUTPUTS / f"{model_name}_isolated_results.json"
            if result_path.exists():
                all_results.extend(json.loads(result_path.read_text()))
            else:
                all_results.append({
                    "model": model_name,
                    "status": "pipeline_error",
                    "error": f"No isolated results JSON produced; returncode={proc.returncode}; log={child_log}",
                    "runtime_sec": time.time() - t0,
                })
            if proc.returncode != 0:
                all_results.append({
                    "model": model_name,
                    "status": "pipeline_error",
                    "error": f"Isolated process exited with returncode {proc.returncode}; see {child_log}",
                    "runtime_sec": time.time() - t0,
                })
            log.info(f"{model_name} finished with returncode {proc.returncode} in {time.time() - t0:.1f}s")
        except subprocess.TimeoutExpired:
            log.error(f"{model_name} timed out")
            all_results.append({"model": model_name, "status": "timeout", "error": "isolated process timed out", "runtime_sec": time.time() - t0})
        except Exception as e:
            log.error(f"{model_name} isolated launch failed: {e}")
            all_results.append({"model": model_name, "status": "pipeline_error", "error": str(e), "runtime_sec": time.time() - t0})
        clear_gpu()

    log.info("\nStep 3: Generating visualizations…\n")
    try:
        generate_visualizations(catalogue, all_results)
    except Exception as e:
        log.error(f"Visualization error: {e}")

    log.info("\nStep 4: Generating report…\n")
    report_path = generate_report(catalogue, all_results)

    log.info("\n" + "=" * 60)
    log.info("PIPELINE COMPLETE")
    log.info("=" * 60)
    total = len(all_results)
    success = sum(1 for r in all_results if r.get("status") == "success")
    log.info(f"  Total runs: {total}")
    log.info(f"  Successful: {success}")
    log.info(f"  Failed: {total - success}")
    log.info(f"  Report: {report_path}")
    log.info(f"  Outputs: {OUTPUTS}")

if __name__ == "__main__":
    main()
