"""Merge a PEFT LoRA adapter (with modules_to_save) into a full-precision base model, one shard at
a time so that the 7B model never has to sit in memory at once. W' = W + scale * B @ A; tensors saved
in full by the adapter (embed_tokens, lm_head) replace the base ones.
Usage: merge_lora.py BASE_DIR ADAPTER_DIR OUT_DIR"""
import json, os, shutil, sys
import torch
from safetensors import safe_open
from safetensors.torch import save_file
base, adapter, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
cfg = json.load(open(os.path.join(adapter, 'adapter_config.json')))
scale = cfg['lora_alpha'] / cfg['r']
A = safe_open(os.path.join(adapter, 'adapter_model.safetensors'), 'pt')
akeys = set(A.keys())
full = {k.replace('base_model.model.', ''): k for k in akeys if 'lora_' not in k}
index = json.load(open(os.path.join(base, 'model.safetensors.index.json')))
bcfg = json.load(open(os.path.join(base, 'config.json')))
merged = replaced = 0
for shard in sorted(set(index['weight_map'].values())):
    f = safe_open(os.path.join(base, shard), 'pt'); out_t = {}
    for name in f.keys():
        w = f.get_tensor(name); dt = w.dtype
        stem = name[:-len('.weight')] if name.endswith('.weight') else None
        la, lb = f'base_model.model.{stem}.lora_A.weight', f'base_model.model.{stem}.lora_B.weight'
        if stem and la in akeys:
            w = (w.float() + scale * (A.get_tensor(lb).float() @ A.get_tensor(la).float())).to(dt); merged += 1
        if name in full:
            w = A.get_tensor(full[name]).to(dt); replaced += 1
        out_t[name] = w.contiguous()
    save_file(out_t, os.path.join(out, shard), metadata={'format': 'pt'}); print(shard, len(out_t), flush=True)
extra = {}
if 'lm_head.weight' in full and 'lm_head.weight' not in index['weight_map']:
    emb = A.get_tensor(full['model.embed_tokens.weight']); head = A.get_tensor(full['lm_head.weight'])
    if torch.equal(emb, head):
        print('lm_head equals embed_tokens: kept tied')
    else:
        dt = torch.bfloat16 if bcfg.get('torch_dtype') == 'bfloat16' else torch.float16
        extra['lm_head.weight'] = head.to(dt); bcfg['tie_word_embeddings'] = False
        save_file(extra, os.path.join(out, 'lm_head.safetensors'), metadata={'format': 'pt'})
        index['weight_map']['lm_head.weight'] = 'lm_head.safetensors'; print('lm_head differs from embed_tokens: untied')
json.dump(index, open(os.path.join(out, 'model.safetensors.index.json'), 'w'), indent=1)
json.dump(bcfg, open(os.path.join(out, 'config.json'), 'w'), indent=1)
for x in ('generation_config.json', 'special_tokens_map.json', 'tokenizer.json', 'tokenizer.model', 'tokenizer_config.json'):
    if os.path.exists(os.path.join(base, x)): shutil.copy(os.path.join(base, x), out)
print(f'merged {merged} LoRA pairs, replaced {replaced} full tensors (scale {scale})')
