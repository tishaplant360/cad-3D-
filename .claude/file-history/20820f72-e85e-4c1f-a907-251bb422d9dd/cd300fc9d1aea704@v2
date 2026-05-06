"""
Render Cadrille STEP/STL exports with pyrender (headless, no pyglet).
Generates side-by-side comparison panels: GT render vs Cadrille pred render.
"""
import os, json
import numpy as np
import trimesh
import pyrender
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

EXPORT_DIR = Path('/workspace/official_runs/results/cadrille/exports')
RENDER_DIR = Path('/workspace/official_runs/results/cadrille/rendered_outputs')
VAL_DIR = Path('/workspace/official_runs/validated/cadrille')
RENDER_DIR.mkdir(parents=True, exist_ok=True)
VAL_DIR.mkdir(parents=True, exist_ok=True)

GT_STLS = {
    '000_13d78484-9f4a-4fb7-c2c5-06c51f9c2766': '/workspace/official_runs/web_gt_benchmark/zero_to_cad_100k/000_13d78484-9f4a-4fb7-c2c5-06c51f9c2766/gt.stl',
    '001_43f528fb-1cf9-0403-f87c-89ad92fcb66a': '/workspace/official_runs/web_gt_benchmark/zero_to_cad_100k/001_43f528fb-1cf9-0403-f87c-89ad92fcb66a/gt.stl',
    '002_dd5bc5ca-7bed-355f-5a06-a76ea6899ea4': '/workspace/official_runs/web_gt_benchmark/zero_to_cad_100k/002_dd5bc5ca-7bed-355f-5a06-a76ea6899ea4/gt.stl',
    '003_483390ae-e220-3ad5-bef2-e7b4dceab6ca': '/workspace/official_runs/web_gt_benchmark/zero_to_cad_100k/003_483390ae-e220-3ad5-bef2-e7b4dceab6ca/gt.stl',
    '004_03268468-a89c-ae45-89f1-65d64c461bc0': '/workspace/official_runs/web_gt_benchmark/zero_to_cad_100k/004_03268468-a89c-ae45-89f1-65d64c461bc0/gt.stl',
}

W, H = 480, 360

def render_mesh(mesh_or_path, out_png):
    if isinstance(mesh_or_path, (str, Path)):
        mesh = trimesh.load(str(mesh_or_path), force='mesh')
    else:
        mesh = mesh_or_path
    if not hasattr(mesh, 'vertices') or len(mesh.vertices) == 0:
        # blank
        Image.new('RGB', (W,H), (200,200,200)).save(out_png)
        return False
    m = pyrender.Mesh.from_trimesh(mesh, smooth=False)
    scene = pyrender.Scene(ambient_light=[0.35,0.35,0.35], bg_color=[0.95,0.95,0.95,1.0])
    scene.add(m)
    bounds = mesh.bounds
    center = bounds.mean(0)
    scale = np.linalg.norm(bounds[1] - bounds[0])
    cam_dist = scale * 2.2
    rx, ry = np.radians(25), np.radians(40)
    cam_pos = center + cam_dist * np.array([
        np.cos(rx)*np.sin(ry), np.sin(rx), np.cos(rx)*np.cos(ry)])
    z_ax = center - cam_pos; z_ax /= np.linalg.norm(z_ax)
    up = np.array([0,1,0])
    x_ax = np.cross(z_ax, up); n = np.linalg.norm(x_ax); x_ax /= (n if n > 1e-9 else 1)
    y_ax = np.cross(x_ax, z_ax)
    pose = np.eye(4)
    pose[:3,0]=x_ax; pose[:3,1]=y_ax; pose[:3,2]=-z_ax; pose[:3,3]=cam_pos
    cam = pyrender.PerspectiveCamera(yfov=np.pi/4)
    scene.add(cam, pose=pose)
    scene.add(pyrender.DirectionalLight(color=[1,1,1], intensity=4.0), pose=pose)
    r = pyrender.OffscreenRenderer(W, H)
    color, _ = r.render(scene)
    r.delete()
    Image.fromarray(color).save(out_png)
    return True


def make_panel(gt_png, pred_png, label, out_panel):
    gap = 10
    full_w = W*2 + gap*3
    full_h = H + 60
    panel = Image.new('RGB', (full_w, full_h), (240,240,240))
    if Path(gt_png).exists():
        panel.paste(Image.open(gt_png).resize((W,H)), (gap, 30))
    if Path(pred_png).exists():
        panel.paste(Image.open(pred_png).resize((W,H)), (W+gap*2, 30))
    draw = ImageDraw.Draw(panel)
    draw.text((gap, 5), "Ground Truth", fill=(50,50,50))
    draw.text((W+gap*2, 5), f"Cadrille Prediction", fill=(50,50,50))
    draw.text((gap, H+35), label, fill=(80,80,80))
    panel.save(out_panel)


# load existing metrics
metrics_path = '/workspace/official_runs/results/cadrille/metrics.json'
with open(metrics_path) as f:
    metrics = json.load(f)

render_records = []
for rec in metrics['records']:
    sid = rec['sample']
    short = sid[:3]
    gt_stl = GT_STLS.get(sid[4:] if '_' in sid[3:4] else sid)
    # match by prefix
    matched_gt = None
    for k, v in GT_STLS.items():
        if k in sid or sid.split('_')[1] in k:
            matched_gt = v
            break
    if matched_gt is None:
        # fallback: match by index
        idx = int(sid.split('_')[0])
        matched_gt = list(GT_STLS.values())[idx]

    gt_png = str(RENDER_DIR / f'{sid}_gt.png')
    pred_png = str(RENDER_DIR / f'{sid}_pred.png')
    panel_png = str(RENDER_DIR / f'{sid}_panel.png')

    print(f"Rendering {sid} …")
    render_mesh(matched_gt, gt_png)

    pred_stl = rec.get('stl')
    if pred_stl and Path(pred_stl).exists():
        ok = render_mesh(pred_stl, pred_png)
        cd = rec.get('chamfer', 'N/A')
        label = f"Sample: {sid[:30]}  |  Chamfer: {cd:.4f}" if isinstance(cd, float) else f"Sample: {sid[:30]}  |  exec failed"
        make_panel(gt_png, pred_png, label, panel_png)
        print(f"  panel saved: {panel_png}")
    else:
        print(f"  no pred STL for {sid}")
        pred_png = None
        panel_png = None

    render_records.append({**rec, 'gt_render': gt_png, 'pred_render': pred_png, 'panel': panel_png})

# save updated metrics with render paths
metrics['rendered'] = True
metrics['render_records'] = render_records
(VAL_DIR / 'metrics.json').write_text(json.dumps(metrics, indent=2))
print("\nCalrille rendering done.")
