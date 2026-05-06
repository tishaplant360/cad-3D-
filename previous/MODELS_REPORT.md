# Raster-to-CAD Models — Availability & Fine-Tunability Survey

**Goal:** find a PHT-CAD-class model that we can actually run, test on mechanical drawings, and fine-tune for our use case.

---

## TL;DR

| Rank | Model | Code | Weights | Input | Year | Verdict |
|------|-------|------|---------|-------|------|---------|
| 1 | **Vitruvion** (Princeton) | ✅ | ✅ | raster image (128×128 sketch render) | ICLR 2022 | **Run today.** Public weights, image→primitives. |
| 2 | **CAD-MLLM** | ✅ | ✅ | image / text / point cloud → CAD command seq | 2024 | Heavy (LLM), but multimodal & active. |
| 3 | **Drawing2CAD** | ✅ | ❌ (no pretrained) | **vector SVG** drawing → CAD cmds | ACM-MM 2025 | Modern, but needs vectorisation step + you'd train from scratch. |
| 4 | **Free2CAD** (SIGGRAPH '22) | ✅ | ⚠️ data host broken | freehand strokes → CAD commands | 2022 | Blocked on dataset/weights download. |
| 5 | **Sketch2CAD** (SIGGRAPH Asia '20) | ✅ | ✅ | sequential sketch strokes | 2020 | Older, stroke-sequence input, not single-pass image. |
| — | **PHT-CAD** | ❌ (README only) | ❌ | raster engineering drawing | arXiv Mar 2025 | **No code, no weights.** Only an ngrok web demo. Dataset (ParaCAD) is on ModelScope. |
| — | **PICASSO** (WACV 2025) | ❌ | ❌ | raster sketch image | 2025 | Author hasn't released code. |
| — | **CAD2Program** (AAAI '25) | ❌ | ❌ | 2D CAD drawing | 2025 | Repo is just the project website. |
| — | **Point2CAD** | ✅ | ✅ | 3D **point cloud** | — | Wrong modality (not 2D image). |

**Recommendation:** start with **Vitruvion** as the runnable baseline. In parallel, **fine-tune a VLM (Qwen-VL or Florence-2) on the ParaCAD dataset** — that's effectively a local re-implementation of PHT-CAD, since PHT-CAD itself is just a Qwen-VL-style backbone with regression heads trained on ParaCAD.

---

## 1. PHT-CAD — what's actually released

- Repo: https://github.com/yuwen-chen616/PHT-CAD — **README + images only**, no source.
- Paper: https://arxiv.org/abs/2503.18147
- Demo: ngrok web UI (typically transient — link in README likely dead).
- **Dataset (ParaCAD) IS released** on ModelScope: https://www.modelscope.cn/datasets/yuwenbonnie/ParaCAD-Dataset/summary — 10.26M annotated drawings train + 3K real industrial drawings test.
- Architecture per paper: VLM backbone + four regression heads (point, line, circle, arc) + 3-stage progressive training (primitive → constraints → annotation alignment).

**Implication:** we cannot run PHT-CAD as-is. We *can* use ParaCAD as ground-truth supervision to train an equivalent system on top of an open VLM.

---

## 2. Vitruvion — the realistic baseline

- Repo: https://github.com/PrincetonLIPS/vitruvion (62 ⭐, last update Apr 2026)
- Paper: ICLR 2022 — https://arxiv.org/abs/2109.14124
- License: not specified in repo (contact authors before commercial use).

### What it does
Transformer trained on SketchGraphs (15M real CAD sketches from Onshape) to autoregressively generate parametric primitives (points, lines, circles, arcs) and constraints from a 128×128 rendered sketch image.

### What's downloadable
```bash
# from download_models.sh:
image_to_primitive.ckpt   # raster → primitives (the one we want)
constraints.ckpt          # primitives → geometric constraints
primitives_raw.ckpt       # unconditional primitive sampling
```
Weights hosted at `https://users.flatironinstitute.org/~wzhou/img2cad/weights/`.

### Hardware
Reference training: 4×V100. Inference fits on a single modern GPU (≥8 GB VRAM should be fine; not officially documented).

### How to run inference
```bash
git clone https://github.com/PrincetonLIPS/vitruvion
cd vitruvion
bash download_models.sh
bash download_data.sh      # ~17 GB (sg_filtered_unique.npy + render_p128_*.npy)
python -m img2cad.evaluation.evaluate_image_to_primitive \
       checkpoint_path=models/image_to_primitive.ckpt \
       sequence_path=data/sg_filtered_unique.npy
```

### Caveats for our use case
- Trained on **128×128 sketch renders**, not full A3 mechanical drawings → expect poor zero-shot transfer to drawings like ours (which have title blocks, dimensions, leaders, hatching).
- No annotation-layer understanding (dimensions, leaders, balloons) — that's specifically what PHT-CAD adds.
- Fine-tuning is supported (`python -m img2cad.train_image_to_primitive`) — we'd need our drawings tokenised into the SketchGraphs primitive vocabulary.

### Use it for
- **Honest baseline number** in your benchmark — "the best public image→primitive model from 2022 gets X precision on our drawings."
- Architecture study (it's a clean reference of the autoregressive approach PHT-CAD argues against).

---

## 3. CAD-MLLM — the modern alternative

- Repo: https://github.com/CAD-MLLM/CAD-MLLM (258 ⭐, very active)
- Paper: https://arxiv.org/abs/2411.04954
- Project: https://cad-mllm.github.io/

### What it does
LLM-based unified model that takes **text, image, OR point cloud** and emits a CAD command sequence. Trained on Omni-CAD (~450K instances with paired text/multi-view images/points/commands).

### Status (May 2025+)
Inference code, training code, evaluation code, and Omni-CAD dataset released.

### Hardware
LLM-class (likely 24+ GB VRAM for inference; check repo for exact spec). Heavier than Vitruvion.

### Use it for
- A **2025-era multimodal baseline**. It's closer in spirit to PHT-CAD (VLM-based reasoning over drawings) than Vitruvion is.
- If we want to fine-tune a multimodal model, this gives us a working LLM+CAD pipeline to start from.

---

## 4. Drawing2CAD — promising but vector-input

- Repo: https://github.com/lllssc/Drawing2CAD (129 ⭐, MIT)
- Paper: https://arxiv.org/abs/2508.18733 (ACM-MM 2025)

### What it does
Sequence-to-sequence transformer (dual-decoder) from **vectorised SVG primitives** to CAD commands. Dataset: CAD-VGDrawing (engineering drawings with 4 views: Front/Top/Right/FrontTopRight).

### Why it's not the obvious pick
Input is **SVG vector**, not raster PNG. To use it on our images, we'd need an SVG-isation step (e.g. potracе, classical primitive extraction, or a learned vectoriser) — which is precisely the problem we're trying to solve. Pretrained weights not advertised.

### Use it for
A reference architecture for "primitives → CAD commands" if we treat our OpenCV/Vitruvion output as the primitive stream and want to lift it to higher-level CAD operations.

---

## 5. Other candidates briefly

- **Free2CAD** (SIGGRAPH 2022, MIT, 162 ⭐): freehand-stroke → CAD commands. README warns dataset/weights hosting is broken — blocked.
- **Sketch2CAD** (SIGGRAPH Asia 2020, MIT, 107 ⭐): older sequential-stroke input.
- **Point2CAD** (428 ⭐, Apache-2.0): 3D point cloud input — wrong modality for raster drawings.
- **PICASSO** (WACV 2025): code not released by author.
- **CAD2Program** (AAAI 2025): repo is the project page only.

---

## 6. The PHT-CAD-equivalent we can build ourselves

Since PHT-CAD is "Qwen-VL backbone + 4 regression heads + 3-stage training on ParaCAD," and ParaCAD **is** released, the realistic recreate-PHT-CAD path is:

1. Pull ParaCAD from ModelScope (10.26M training drawings, 3K real industrial test set).
2. Pick an open VLM as backbone — most likely **Qwen2-VL-2B/7B** or **Florence-2-base/large** (both Apache-2.0, both fine-tuneable on a single A100/H100).
3. Replace LM head with regression heads for primitive params (point xy, line endpoints, circle center+radius, arc params).
4. Implement the 3-stage curriculum from the paper (primitive → constraints → annotation alignment).

This is roughly a 2–4 week engineering effort if you've fine-tuned a VLM before. The ParaCAD dataset alone makes it feasible — that's the only PHT-CAD asset you actually need from the authors.

---

## 7. Concrete next steps

Suggested order:

1. **This week:** clone Vitruvion, run inference on our test images (`input.png` and 3–5 mechanical drawings from Wikimedia Commons / PICRYL / NIST). Record its precision on our images as the published-model baseline.
2. **Next week:** stand up CAD-MLLM inference, repeat. Now we have classical (OpenCV) + 2022 SOTA (Vitruvion) + 2024 SOTA (CAD-MLLM) on the same images.
3. **Decision point:** based on those numbers, decide whether to (a) fine-tune Vitruvion on our mechanical drawings, (b) fine-tune CAD-MLLM, or (c) commit to the ParaCAD + Qwen-VL recreate-PHT-CAD path.

A ready-to-run setup script for step 1 is at `setup_vitruvion.sh`.

---

## Sources

- PHT-CAD repo: https://github.com/yuwen-chen616/PHT-CAD
- PHT-CAD paper: https://arxiv.org/abs/2503.18147
- ParaCAD dataset: https://www.modelscope.cn/datasets/yuwenbonnie/ParaCAD-Dataset/summary
- Vitruvion: https://github.com/PrincetonLIPS/vitruvion
- CAD-MLLM: https://github.com/CAD-MLLM/CAD-MLLM
- Drawing2CAD: https://github.com/lllssc/Drawing2CAD
- CAD2Program: https://github.com/manycore-research/CAD2Program
- Free2CAD: https://github.com/Enigma-li/Free2CAD
- Awesome Neural CAD list: https://bunnysocrazy.com/
