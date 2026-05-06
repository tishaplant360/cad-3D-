from pathlib import Path
import sys, time, json, traceback, io
sys.path.insert(0, '/workspace/models/star-vector')
import torch
from PIL import Image, ImageDraw, ImageFont
from transformers import AutoModelForCausalLM
from starvector.data.util import process_and_rasterize_svg
import cairosvg

ROOT=Path('/workspace/official_runs')
IN=ROOT/'preprocessed_mech2d_full'/'starvector'
SRC=ROOT/'preprocessed_mech2d_full'/'source'
OUT=ROOT/'results'/'starvector_mech2d_full'
RAW=OUT/'raw_outputs'; REND=OUT/'rendered_outputs'; PAN=OUT/'comparison_panels'
for p in [RAW, REND, PAN]: p.mkdir(parents=True, exist_ok=True)
try:
    FB=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
    F=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
except Exception:
    FB=F=ImageFont.load_default()

def fit(img, size=(520,420)):
    img=img.convert('RGB'); img.thumbnail(size, Image.Resampling.LANCZOS)
    can=Image.new('RGB', size, 'white'); can.paste(img, ((size[0]-img.width)//2,(size[1]-img.height)//2)); return can

def make_panel(stem, src_img, clean_img, out_img, note):
    can=Image.new('RGB',(1650,620),'white'); d=ImageDraw.Draw(can)
    d.rectangle((0,0,1650,78), fill=(28,36,48))
    d.text((24,18), f'StarVector: raster mechanical drawing -> SVG | {stem}', font=FB, fill='white')
    labels=['Original raster','Cleaned model input','Rendered SVG output']
    for x,label,img in [(35,labels[0],src_img),(565,labels[1],clean_img),(1095,labels[2],out_img)]:
        d.text((x,96), label, font=FB, fill=(20,20,20)); can.paste(fit(img),(x,130))
    d.text((35,565), note[:180], font=F, fill=(40,40,40))
    can.save(PAN/f'{stem}_comparison.png')

model_id='starvector/starvector-8b-im2svg'
model=AutoModelForCausalLM.from_pretrained(model_id, torch_dtype=torch.float16, trust_remote_code=True).cuda().eval()
processor=model.model.processor
metrics=[]
for img_path in sorted(IN.glob('*_starvector_input.png')):
    stem=img_path.name.replace('_starvector_input.png','')
    t=time.time()
    try:
        image_pil=Image.open(img_path).convert('RGB')
        image=processor(image_pil, return_tensors='pt')['pixel_values'].cuda()
        if image.shape[0] != 1: image=image.squeeze(0)
        with torch.no_grad(): raw_svg=model.generate_im2svg({'image': image}, max_length=4000)[0]
        svg, raster = process_and_rasterize_svg(raw_svg)
        (RAW/f'{stem}.svg').write_text(svg)
        png_path=REND/f'{stem}.png'
        try:
            cairosvg.svg2png(bytestring=svg.encode(), write_to=str(png_path), output_width=1024, output_height=1024)
            out_img=Image.open(png_path).convert('RGB')
        except Exception:
            out_img=raster.convert('RGB') if hasattr(raster, 'convert') else Image.new('RGB',(1024,1024),'white')
            out_img.save(png_path)
        src_img=Image.open(SRC/f'{stem}.png').convert('RGB') if (SRC/f'{stem}.png').exists() else image_pil
        make_panel(stem, src_img, image_pil, out_img, f'Expected input: raster image. Output: SVG rendered to PNG. Runtime {time.time()-t:.1f}s')
        metrics.append({'sample':stem,'status':'ok','seconds':round(time.time()-t,2),'svg_chars':len(svg)})
        print('ok', stem)
    except Exception as e:
        traceback.print_exc(); metrics.append({'sample':stem,'status':'error','error':str(e),'seconds':round(time.time()-t,2)})
(OUT/'metrics.json').write_text(json.dumps(metrics, indent=2))
