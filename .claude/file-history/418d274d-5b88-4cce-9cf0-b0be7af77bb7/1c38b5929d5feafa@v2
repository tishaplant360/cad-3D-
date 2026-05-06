import sys
sys.path.insert(0, "/workspace/scripts")
import numpy as np
import torch
from transformers import AutoTokenizer
from cad_recode_model import CADRecode

DEVICE = "cuda"
MODEL_ID = "filapro/cad-recode-v1.5"
MODEL_CACHE = "/workspace/models/cad_recode"
N_PTS = 256

tok = AutoTokenizer.from_pretrained(MODEL_ID, cache_dir=MODEL_CACHE, trust_remote_code=True)

PC_TOKEN = "<point_cloud>"
if PC_TOKEN not in tok.get_vocab():
    tok.add_special_tokens({"additional_special_tokens": [PC_TOKEN]})
PC_TOKEN_ID = tok.convert_tokens_to_ids(PC_TOKEN)
print(f"PC_TOKEN_ID: {PC_TOKEN_ID}")
print(f"Vocab size: {len(tok)}")

# Build prompt
prompt = "<|im_start|>user\n" + PC_TOKEN * N_PTS + "\n<|im_end|>\n<|im_start|>assistant\n"
enc = tok(prompt, return_tensors="pt")
input_ids = enc["input_ids"]
attention_mask = enc["attention_mask"]

print(f"input_ids shape: {input_ids.shape}")
print(f"attention_mask shape: {attention_mask.shape}")

# Count how many PC tokens
n_pc = (input_ids == PC_TOKEN_ID).sum().item()
print(f"PC tokens in input_ids: {n_pc}")

pc_positions = (input_ids == PC_TOKEN_ID)
print(f"pc_positions sum: {pc_positions.sum().item()}")

# Now check sentinel approach
attn = attention_mask.float()
attn[pc_positions] = -1.0
print(f"attn -1 count: {(attn == -1).sum().item()}")
print(f"attn shape: {attn.shape}")

# Check what forward would see
b = 0
mask = (attn[b] == -1)
print(f"mask (per batch) shape: {mask.shape}, n_true: {mask.sum().item()}")
indices = mask.nonzero(as_tuple=True)[0]
print(f"indices shape: {indices.shape}, max: {indices.max().item() if len(indices) > 0 else 'N/A'}")
print(f"indices min: {indices.min().item() if len(indices) > 0 else 'N/A'}")

# Simulate embed_tokens shape
hidden_size = 1536
seq_len = input_ids.shape[1]
print(f"seq_len: {seq_len}")
print(f"indices max should be < {seq_len}")

# Key check: is indices.max() < seq_len?
if len(indices) > 0 and indices.max().item() >= seq_len:
    print("ERROR: index out of bounds!")
else:
    print("OK: all indices in bounds")

# Dummy test of index_copy_
dummy_embed = torch.zeros(seq_len, hidden_size)
dummy_pc = torch.ones(N_PTS, hidden_size)
n = int(mask.sum().item())
print(f"Attempting index_copy_: dest ({seq_len},{hidden_size}), indices ({n},), src ({n},{hidden_size})")
dummy_embed.index_copy_(0, indices, dummy_pc[:n])
print("index_copy_ succeeded on CPU!")
