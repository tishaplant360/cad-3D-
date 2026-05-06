from pathlib import Path
import time, json, traceback
import torch
from PIL import Image
from transformers import AutoProcessor
try:
    from transformers import Qwen3VLForConditionalGeneration as ModelCls
    MODEL_KW = {}
except ImportError:
    from transformers import AutoModelForVision2Seq as ModelCls
    MODEL_KW = {'trust_remote_code': True}

ROOT=Path('/workspace/official_runs')
VIEW_ROOT=ROOT/'proxy3d_mech2d'/'zero_to_cad_views'
OUT=ROOT/'results'/'zero_to_cad_mech2d_proxy3d'
RAW=OUT/'raw_outputs'; RAW.mkdir(parents=True, exist_ok=True)
MODEL_ID='ADSKAILab/Zero-To-CAD-Qwen3-VL-2B'
model=ModelCls.from_pretrained(MODEL_ID, torch_dtype='auto', device_map='auto', **MODEL_KW).eval()
processor=AutoProcessor.from_pretrained(MODEL_ID)
metrics=[]
for sample_dir in sorted([p for p in VIEW_ROOT.iterdir() if p.is_dir()]):
    stem=sample_dir.name; t=time.time()
    try:
        views=[Image.open(sample_dir/f'view_{i}.png').convert('RGB') for i in range(8)]
        messages=[
            {'role':'system','content':'You are a CAD code assistant. Given multiple rendered views of a 3D shape, generate clean, well-structured CadQuery Python code that accurately reproduces the geometry.'},
            {'role':'user','content':[{'type':'image','image':v} for v in views] + [{'type':'text','text':'Generate CadQuery code for this shape. Output only Python code.'}]}
        ]
        text=processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        inputs=processor(text=text, images=views, return_tensors='pt').to(model.device)
        with torch.no_grad():
            output_ids=model.generate(**inputs, max_new_tokens=2048)
        output_text=processor.batch_decode(output_ids[:, inputs.input_ids.shape[1]:], skip_special_tokens=True)[0]
        (RAW/f'{stem}.py').write_text(output_text)
        metrics.append({'sample':stem,'status':'ok','seconds':round(time.time()-t,2),'code_chars':len(output_text)})
        print('ok', stem, len(output_text))
    except Exception as e:
        traceback.print_exc(); metrics.append({'sample':stem,'status':'error','error':str(e),'seconds':round(time.time()-t,2)})
(OUT/'metrics.json').write_text(json.dumps(metrics, indent=2))
