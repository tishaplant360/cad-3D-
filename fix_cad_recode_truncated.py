"""Re-run CAD-Recode inference for truncated parts with max_new_tokens=1536."""
import sys, time, json, traceback
from pathlib import Path
sys.path.insert(0, '/workspace/scripts')
import numpy as np, torch
from transformers import AutoTokenizer
from cad_recode_model import CADRecode

ROOT = Path('/workspace/official_runs')
DATA = ROOT / 'proxy3d_mech2d' / 'cad_recode_npz'
OUT  = ROOT / 'results' / 'cad_recode_mech2d_proxy3d'
RAW  = OUT / 'raw_outputs'
RAW.mkdir(parents=True, exist_ok=True)

MODEL_CACHE = '/workspace/models/cad_recode'
DEVICE = 'cuda' if torch.cuda.is_available() else 'cpu'
MAX_TOKENS = 1536   # was 768 — doubled to fix truncation on complex profiles

TARGETS = ['spur_gear_drawing', 'stepped_shaft_drawing']

def fps(pts, n=256):
    if len(pts) <= n:
        idx = np.random.choice(len(pts), n - len(pts), replace=True) if len(pts) < n else []
        return np.vstack([pts, pts[idx]]) if len(pts) < n else pts
    sel = [0]; d = np.full(len(pts), np.inf)
    for _ in range(n - 1):
        nd = np.sum((pts - pts[sel[-1]])**2, axis=1)
        d = np.minimum(d, nd)
        sel.append(int(np.argmax(d)))
    return pts[sel]

print('Loading tokenizer...')
tok = AutoTokenizer.from_pretrained(
    'Qwen/Qwen2-1.5B', cache_dir=MODEL_CACHE,
    pad_token='<|im_end|>', padding_side='left')

print('Loading model...')
try:
    import flash_attn; attn = 'flash_attention_2'
except Exception:
    attn = 'eager'
model = CADRecode.from_pretrained(
    'filapro/cad-recode-v1.5', cache_dir=MODEL_CACHE,
    torch_dtype='auto', attn_implementation=attn
).eval().to(DEVICE)
print(f'Model on {DEVICE}')

im_start = tok('<|im_start|>')['input_ids'][0]

existing = json.loads((OUT / 'metrics.json').read_text()) if (OUT / 'metrics.json').exists() else []
existing_map = {e['sample']: e for e in existing}

for stem in TARGETS:
    f = DATA / f'{stem}.npz'
    if not f.exists():
        print(f'SKIP {stem}: no npz'); continue
    t = time.time()
    try:
        pts = np.load(f)['points'].astype(np.float32)
        pts = fps(pts, 256)
        ids  = [tok.pad_token_id] * len(pts) + [im_start]
        mask = [-1] * len(pts) + [1]
        with torch.no_grad():
            out = model.generate(
                input_ids    = torch.tensor(ids).unsqueeze(0).to(DEVICE),
                attention_mask = torch.tensor(mask).unsqueeze(0).to(DEVICE),
                point_cloud  = torch.tensor(pts).unsqueeze(0).to(DEVICE),
                max_new_tokens = MAX_TOKENS,
                pad_token_id = tok.pad_token_id,
            )
        code = tok.decode(out[0][len(ids):], skip_special_tokens=True).strip()
        (RAW / f'{stem}.py').write_text(code)
        elapsed = round(time.time() - t, 2)
        existing_map[stem] = {'sample': stem, 'status': 'ok', 'seconds': elapsed,
                              'code_chars': len(code), 'max_new_tokens': MAX_TOKENS}
        print(f'OK {stem}  chars={len(code)}  t={elapsed}s')
        print('--- code ---'); print(code); print('---')
    except Exception as e:
        traceback.print_exc()
        existing_map[stem] = {'sample': stem, 'status': 'error', 'error': str(e),
                              'seconds': round(time.time() - t, 2)}

(OUT / 'metrics.json').write_text(json.dumps(list(existing_map.values()), indent=2))
print('DONE')
