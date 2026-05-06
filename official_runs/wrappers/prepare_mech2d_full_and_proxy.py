from pathlib import Path
from PIL import Image, ImageOps, ImageDraw, ImageFont
import shutil, json, textwrap, math
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = Path('/workspace/official_runs')
SRC = Path('/workspace/inputs/engineering_drawings')
OUT = ROOT / 'preprocessed_mech2d_full'
PROXY = ROOT / 'proxy3d_mech2d'

for p in [OUT/'source', OUT/'clean_1024', OUT/'cad_coder', OUT/'starvector', OUT/'omnisvg',
          PROXY/'mesh_stl', PROXY/'cad_recode_npz', PROXY/'point2cad_xyzc',
          PROXY/'zero_to_cad_views', PROXY/'cadrille_data'/'deepcad_test_mesh', PROXY/'cadreasoner_stl']:
    p.mkdir(parents=True, exist_ok=True)

mapping = {
    'flange_drawing': '005_flange.stl',
    'hex_nut_drawing': '010_hex_nut.stl',
    'l_bracket_drawing': '006_l_bracket.stl',
    'stepped_shaft_drawing': '001_stepped_shaft.stl',
    't_bracket_orthographic': '008_t_bracket.stl',
}
mesh_source = Path('/workspace/official_runs/prepared/cadrille_data/deepcad_test_mesh')

def clean_image(img):
    img = img.convert('L')
    img = ImageOps.autocontrast(img)
    img = img.point(lambda p: 0 if p < 220 else 255, 'L')
    inv = ImageOps.invert(img)
    bbox = inv.getbbox()
    if bbox:
        pad = 30
        x0,y0,x1,y1 = bbox
        img = img.crop((max(0,x0-pad), max(0,y0-pad), min(img.width,x1+pad), min(img.height,y1+pad)))
    side = max(img.size)
    canvas = Image.new('L', (side, side), 255)
    canvas.paste(img, ((side-img.width)//2, (side-img.height)//2))
    return canvas.resize((1024,1024), Image.Resampling.LANCZOS).convert('RGB')

def make_spur_gear_proxy(path):
    # Simple extruded gear-like proxy for the drawing without a matched GT STL.
    verts2=[]
    n=24
    for i in range(n*2):
        a = 2*math.pi*i/(n*2)
        r = 1.0 if i % 2 == 0 else 0.82
        verts2.append((r*math.cos(a), r*math.sin(a)))
    h=0.22
    N=len(verts2)
    verts=[]
    for z in [-h/2,h/2]:
        verts.extend([(x,y,z) for x,y in verts2])
    bottom_center=len(verts); verts.append((0,0,-h/2))
    top_center=len(verts); verts.append((0,0,h/2))
    faces=[]
    for i in range(N):
        j=(i+1)%N
        faces.append((bottom_center,j,i))
        faces.append((top_center,i+N,j+N))
        faces.append((i,j,j+N))
        faces.append((i,j+N,i+N))
    gear = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)
    gear.export(path)

def normalize_mesh(mesh):
    mesh = mesh.copy()
    center = (mesh.bounds[0] + mesh.bounds[1]) / 2.0
    mesh.apply_translation(-center)
    scale = max(mesh.extents.max(), 1e-8)
    mesh.apply_scale(1.0/scale)
    return mesh

def sample_points_and_labels(mesh, n=4096):
    pts, face_idx = trimesh.sample.sample_surface(mesh, n)
    normals = mesh.face_normals[face_idx]
    axis = np.argmax(np.abs(normals), axis=1)
    sign = (normals[np.arange(len(normals)), axis] > 0).astype(np.int32)
    labels = axis * 2 + sign
    return pts.astype(np.float32), labels.astype(np.float32)

def render_mesh_views(mesh, outdir, stem):
    outdir.mkdir(parents=True, exist_ok=True)
    mesh = normalize_mesh(mesh)
    verts = mesh.vertices
    faces = mesh.faces
    angles = [(25,35),(25,125),(25,215),(25,305),(80,0),(5,0),(35,65),(35,245)]
    for i,(elev,azim) in enumerate(angles):
        fig = plt.figure(figsize=(4,4), facecolor='white')
        ax = fig.add_subplot(111, projection='3d')
        poly = Poly3DCollection(verts[faces], alpha=1.0, linewidths=0.08, edgecolor=(0.25,0.25,0.25))
        poly.set_facecolor((0.78,0.82,0.86))
        ax.add_collection3d(poly)
        lim = 0.75
        ax.set_xlim(-lim,lim); ax.set_ylim(-lim,lim); ax.set_zlim(-lim,lim)
        ax.view_init(elev=elev, azim=azim)
        ax.set_axis_off()
        ax.set_box_aspect([1,1,1])
        fig.tight_layout(pad=0)
        fig.savefig(outdir / f'view_{i}.png', dpi=160, bbox_inches='tight', pad_inches=0.02)
        plt.close(fig)

manifest=[]
for img_path in sorted(SRC.glob('*.png')):
    stem = img_path.stem
    shutil.copy2(img_path, OUT/'source'/f'{stem}.png')
    c = clean_image(Image.open(img_path))
    for sub, suffix in [('clean_1024','clean'),('cad_coder','cadcoder_input'),('starvector','starvector_input'),('omnisvg','omnisvg_input')]:
        c.save(OUT/sub/f'{stem}_{suffix}.png')
    row = {'id': stem, 'source_image': str(img_path), 'clean_image': str(OUT/'clean_1024'/f'{stem}_clean.png')}
    if stem in mapping:
        stl_src = mesh_source / mapping[stem]
        stl_dst = PROXY/'mesh_stl'/f'{stem}.stl'
        shutil.copy2(stl_src, stl_dst)
        mesh_kind = 'matched_synthetic_gt_mesh'
    elif stem == 'spur_gear_drawing':
        stl_dst = PROXY/'mesh_stl'/f'{stem}.stl'
        make_spur_gear_proxy(stl_dst)
        mesh_kind = 'rough_generated_proxy_mesh_no_gt'
    else:
        row['mesh_status'] = 'missing'
        manifest.append(row)
        continue

    mesh = trimesh.load_mesh(stl_dst)
    mesh = normalize_mesh(mesh)
    mesh.export(stl_dst)
    shutil.copy2(stl_dst, PROXY/'cadrille_data'/'deepcad_test_mesh'/f'{stem}.stl')
    shutil.copy2(stl_dst, PROXY/'cadreasoner_stl'/f'{stem}.stl')

    pts, labels = sample_points_and_labels(mesh, 4096)
    np.savez(PROXY/'cad_recode_npz'/f'{stem}.npz', points=pts)
    xyzc = np.column_stack([pts, labels])
    np.savetxt(PROXY/'point2cad_xyzc'/f'{stem}.xyzc', xyzc, fmt='%.8f')
    render_mesh_views(mesh, PROXY/'zero_to_cad_views'/stem, stem)

    row.update({
        'mesh_kind': mesh_kind,
        'mesh_stl': str(stl_dst),
        'cad_recode_npz': str(PROXY/'cad_recode_npz'/f'{stem}.npz'),
        'point2cad_xyzc': str(PROXY/'point2cad_xyzc'/f'{stem}.xyzc'),
        'zero_to_cad_views_dir': str(PROXY/'zero_to_cad_views'/stem),
        'cadrille_dataset_stl': str(PROXY/'cadrille_data'/'deepcad_test_mesh'/f'{stem}.stl'),
        'cadreasoner_stl': str(PROXY/'cadreasoner_stl'/f'{stem}.stl')
    })
    manifest.append(row)

prompt = 'The image is a mechanical engineering drawing. Generate executable CadQuery Python code for the represented part. Ignore dimensions, text, borders, and title blocks. Output only code.'
with (OUT/'cad_coder'/'mech2d_clean_cadcoder.jsonl').open('w') as w:
    for i,row in enumerate(manifest):
        w.write(json.dumps({'question_id': i+10000, 'image': f"{row['id']}_cadcoder_input.png", 'text': prompt, 'category':'mech2d_proxy', 'ground_truth': ''})+'\n')

(PROXY/'manifest.json').write_text(json.dumps(manifest, indent=2))
(OUT/'manifest.json').write_text(json.dumps(manifest, indent=2))
readme = '''# Full mechanical raster preprocessing and proxy-3D inputs

Fair direct 2D image inputs are under `preprocessed_mech2d_full/{cad_coder,starvector,omnisvg}`.

Proxy 3D inputs are under `proxy3d_mech2d`. Five drawings use matched synthetic GT STL already present on the machine. `spur_gear_drawing` uses a rough generated gear proxy because no matched STL was found.

Use proxy results only as a pipeline test: raster drawing -> cleaned/routed input -> GT/proxy mesh -> model expected input -> model output. Do not report them as direct raster understanding by the 3D-only model.
'''
(OUT/'README.md').write_text(readme)
(PROXY/'README.md').write_text(readme)
print('prepared', len(manifest), 'samples')
print('OUT', OUT)
print('PROXY', PROXY)
