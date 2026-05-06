from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json, re, math, traceback, multiprocessing as mp, os
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

ROOT = Path('/workspace/official_runs')
OUT = ROOT/'results'/'visual_output_foreverymodel'/'proxy3d_generated_code_vs_initial'
EXPORTS = OUT/'exports'
PANELS = OUT/'comparison_panels'
METRICS = []
for p in [OUT, EXPORTS, PANELS]: p.mkdir(parents=True, exist_ok=True)

SRC_IMAGES = Path('/workspace/inputs/engineering_drawings')
PROXY = ROOT/'proxy3d_mech2d'

try:
    FB = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
    F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 16)
    FS = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
except Exception:
    FB=F=FS=ImageFont.load_default()

MODELS = {
    'CAD-Recode': {
        'raw': ROOT/'results'/'cad_recode_mech2d_proxy3d'/'raw_outputs',
        'pattern': '*.py',
        'expected': 'Proxy 3D point cloud sampled from matched/proxy STL',
        'proxy_kind': 'pointcloud',
    },
    'Cadrille': {
        'raw': ROOT/'results'/'cadrille_mech2d_proxy3d_official'/'raw_outputs',
        'pattern': '*.py',
        'expected': 'Proxy STL dataset, official Cadrille pc mode',
        'proxy_kind': 'stl',
    },
    'Zero-To-CAD': {
        'raw': ROOT/'results'/'zero_to_cad_mech2d_proxy3d'/'raw_outputs',
        'pattern': '*.py',
        'expected': '8 rendered views from matched/proxy STL',
        'proxy_kind': 'views',
    },
    'CADReasoner': {
        'raw': ROOT/'results'/'cadreasoner_mech2d_proxy3d_official'/'raw_outputs'/'cadreasoner_stl'/'1',
        'pattern': '*/*.py',
        'expected': 'Proxy STL rendered by official CADReasoner loop',
        'proxy_kind': 'stl',
    },
}

def clean_code(code):
    code = code.strip()
    if '```' in code:
        blocks = re.findall(r'```(?:python)?\s*(.*?)```', code, flags=re.S|re.I)
        if blocks: code = blocks[0].strip()
    return code

def stem_from_path(model, path):
    if model == 'CADReasoner':
        return path.parent.name
    s = path.stem
    if '+' in s: s = s.split('+')[0]
    return s

def worker(code_path, stl_path, step_path, q):
    try:
        import cadquery as cq
        import math, numpy as np
        code = clean_code(Path(code_path).read_text(errors='replace'))
        ns = {'cq': cq, 'cadquery': cq, 'math': math, 'np': np}
        exec(compile(code, str(code_path), 'exec'), ns)
        obj = None
        for name in ['result','r','solid','body','compound','part','model','obj']:
            if name in ns:
                obj = ns[name]
                break
        if obj is None:
            # Last resort: find the first Workplane-like object.
            for v in ns.values():
                if v.__class__.__name__ in ['Workplane','Shape','Compound','Solid']:
                    obj = v; break
        if obj is None:
            raise RuntimeError('No CadQuery output variable found: tried result/r/solid/body/compound')
        cq.exporters.export(obj, str(stl_path))
        try:
            cq.exporters.export(obj, str(step_path))
            step_ok=True
        except Exception:
            step_ok=False
        q.put({'exec_ok': True, 'stl_ok': Path(stl_path).exists(), 'step_ok': step_ok, 'error': None})
    except Exception as e:
        q.put({'exec_ok': False, 'stl_ok': False, 'step_ok': False, 'error': ''.join(traceback.format_exception_only(type(e), e)).strip()})

def run_code(model, stem, code_path):
    model_dir = EXPORTS/model.replace(' ','_').replace('-','_')
    model_dir.mkdir(parents=True, exist_ok=True)
    stl = model_dir/f'{stem}.stl'
    step = model_dir/f'{stem}.step'
    q = mp.Queue()
    p = mp.Process(target=worker, args=(str(code_path), str(stl), str(step), q))
    p.start(); p.join(45)
    if p.is_alive():
        p.terminate(); p.join()
        return {'exec_ok': False, 'stl_ok': False, 'step_ok': False, 'error': 'timeout executing CadQuery code', 'stl': str(stl), 'step': str(step)}
    res = q.get() if not q.empty() else {'exec_ok': False, 'stl_ok': False, 'step_ok': False, 'error': f'process exited without result code {p.exitcode}'}
    res['stl'] = str(stl); res['step'] = str(step)
    return res

def fit(img, size=(500,360), bg='white'):
    img=img.convert('RGB'); img.thumbnail(size, Image.Resampling.LANCZOS)
    can=Image.new('RGB', size, bg); can.paste(img, ((size[0]-img.width)//2,(size[1]-img.height)//2)); return can

def render_mesh_image(stl_path):
    mesh = trimesh.load_mesh(stl_path)
    if isinstance(mesh, trimesh.Scene):
        mesh = trimesh.util.concatenate([g for g in mesh.geometry.values()])
    mesh = mesh.copy()
    if len(mesh.vertices) == 0: raise RuntimeError('empty mesh')
    center=(mesh.bounds[0]+mesh.bounds[1])/2; mesh.apply_translation(-center)
    scale=max(mesh.extents.max(), 1e-9); mesh.apply_scale(1.0/scale)
    fig=plt.figure(figsize=(5,3.6), facecolor='white')
    ax=fig.add_subplot(111, projection='3d')
    poly=Poly3DCollection(mesh.vertices[mesh.faces], linewidths=0.05, edgecolor=(0.25,0.25,0.25), alpha=1.0)
    poly.set_facecolor((0.72,0.78,0.84))
    ax.add_collection3d(poly)
    ax.set_xlim(-.65,.65); ax.set_ylim(-.65,.65); ax.set_zlim(-.65,.65)
    ax.view_init(elev=28, azim=38); ax.set_axis_off(); ax.set_box_aspect([1,1,1])
    fig.tight_layout(pad=0)
    import io
    buf=io.BytesIO(); fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', pad_inches=0.02); plt.close(fig); buf.seek(0)
    return Image.open(buf).convert('RGB')

def proxy_image(model, stem, kind):
    try:
        if kind == 'views':
            imgs=[]
            d=PROXY/'zero_to_cad_views'/stem
            for i in range(8):
                p=d/f'view_{i}.png'
                if p.exists(): imgs.append(Image.open(p).convert('RGB'))
            if imgs:
                thumb_w, thumb_h = 145, 145
                can=Image.new('RGB',(4*thumb_w,2*thumb_h),'white')
                for idx,img in enumerate(imgs[:8]):
                    img=fit(img,(thumb_w,thumb_h)); can.paste(img, ((idx%4)*thumb_w,(idx//4)*thumb_h))
                return can
        elif kind == 'pointcloud':
            p=PROXY/'cad_recode_npz'/f'{stem}.npz'
            pts=np.load(p)['points']
            fig=plt.figure(figsize=(5,3.6), facecolor='white'); ax=fig.add_subplot(111, projection='3d')
            ax.scatter(pts[:,0],pts[:,1],pts[:,2],s=1,c=pts[:,2],cmap='viridis')
            ax.view_init(elev=25, azim=40); ax.set_axis_off(); ax.set_box_aspect([1,1,1])
            fig.tight_layout(pad=0)
            import io
            buf=io.BytesIO(); fig.savefig(buf, format='png', dpi=150, bbox_inches='tight', pad_inches=0.02); plt.close(fig); buf.seek(0)
            return Image.open(buf).convert('RGB')
        else:
            p=PROXY/'mesh_stl'/f'{stem}.stl'
            if p.exists(): return render_mesh_image(p)
    except Exception:
        pass
    return Image.new('RGB',(500,360),'white')

def chamfer(gt_stl, pred_stl, n=4096):
    try:
        gt=trimesh.load_mesh(gt_stl); pr=trimesh.load_mesh(pred_stl)
        if isinstance(gt,trimesh.Scene): gt=trimesh.util.concatenate(list(gt.geometry.values()))
        if isinstance(pr,trimesh.Scene): pr=trimesh.util.concatenate(list(pr.geometry.values()))
        for m in [gt, pr]:
            c=(m.bounds[0]+m.bounds[1])/2; m.apply_translation(-c); s=max(m.extents.max(),1e-9); m.apply_scale(1/s)
        a,_=trimesh.sample.sample_surface(gt,n); b,_=trimesh.sample.sample_surface(pr,n)
        from scipy.spatial import cKDTree
        da,_=cKDTree(a).query(b,k=1); db,_=cKDTree(b).query(a,k=1)
        return float(np.mean(da**2)+np.mean(db**2))
    except Exception:
        return None

def code_snippet(path, max_chars=850):
    txt = clean_code(path.read_text(errors='replace'))
    txt = txt[:max_chars] + ('\n...' if len(txt) > max_chars else '')
    return txt

def draw_multiline(d, xy, txt, font, fill, width=90, line_h=18):
    import textwrap
    x,y=xy
    for para in str(txt).split('\n'):
        lines = textwrap.wrap(para, width=width, replace_whitespace=False) or ['']
        for line in lines:
            d.text((x,y), line, font=font, fill=fill); y+=line_h
    return y

def make_panel(model, stem, code_path, res, expected, kind, cd):
    src = SRC_IMAGES/f'{stem}.png'
    src_img = Image.open(src).convert('RGB') if src.exists() else Image.new('RGB',(500,360),'white')
    proxy_img = proxy_image(model, stem, kind)
    if res['stl_ok'] and Path(res['stl']).exists():
        try: out_img = render_mesh_image(res['stl'])
        except Exception as e: out_img = Image.new('RGB',(500,360),'white'); res['render_error']=str(e)
    else:
        out_img = Image.new('RGB',(500,360),'white')
        dd=ImageDraw.Draw(out_img); dd.text((30,150), 'No executable CAD output', font=FB, fill=(150,30,30)); draw_multiline(dd,(30,190),res.get('error','unknown error'),FS,(80,30,30),50,16)
    W,H=1660,760
    can=Image.new('RGB',(W,H),'white'); d=ImageDraw.Draw(can)
    d.rectangle((0,0,W,86), fill=(30,38,50))
    status = 'OK' if res['stl_ok'] else 'FAILED'
    d.text((24,18), f'{model}: generated code visual output vs initial raster | {stem}', font=FB, fill='white')
    d.text((24,52), f'Expected model input: {expected}   |   Code exec/export: {status}', font=FS, fill=(230,235,240))
    cols=[(30,'Initial 2D raster drawing',src_img),(575,'Model expected/proxy input',proxy_img),(1120,'Rendered generated code output',out_img)]
    for x,label,img in cols:
        d.text((x,105),label,font=FB,fill=(20,20,20)); can.paste(fit(img),(x,140))
    note = f'Raw code: {code_path}\nSTL: {res.get("stl")}\nError: {res.get("error") or "none"}'
    if cd is not None: note += f'\nChamfer vs proxy GT: {cd:.6f}'
    d.rectangle((30,525,1630,742), outline=(210,210,210), fill=(248,248,248))
    d.text((45,540),'Generated code snippet',font=FB,fill=(20,20,20))
    snippet = code_snippet(code_path)
    draw_multiline(d,(45,575),snippet,FS,(35,35,35),width=185,line_h=15)
    out_dir = PANELS/model.replace(' ','_').replace('-','_')
    out_dir.mkdir(parents=True, exist_ok=True)
    panel_path = out_dir/f'{stem}_comparison.png'
    can.save(panel_path)
    return str(panel_path)

if __name__ == '__main__':
    for model, cfg in MODELS.items():
        raw = cfg['raw']
        if not raw.exists():
            continue
        for path in sorted(raw.glob(cfg['pattern'])):
            if '.ipynb_checkpoints' in str(path): continue
            stem = stem_from_path(model, path)
            res = run_code(model, stem, path)
            gt = PROXY/'mesh_stl'/f'{stem}.stl'
            cd = chamfer(gt, res['stl']) if res.get('stl_ok') and gt.exists() else None
            panel_path = make_panel(model, stem, path, res, cfg['expected'], cfg['proxy_kind'], cd)
            row = {'model': model, 'sample': stem, 'code': str(path), 'panel': panel_path, **res, 'chamfer_vs_proxy': cd}
            METRICS.append(row)
            print(model, stem, 'stl_ok=', res['stl_ok'], 'error=', res.get('error'))
    (OUT/'metrics.json').write_text(json.dumps(METRICS, indent=2))
    print('WROTE', OUT)
