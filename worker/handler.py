"""Klasa Magic cloud worker (RunPod Serverless).

Input:  {"input": {"tier": "v1|v2|v3|v4|r5", "prompt": str,
                   "image": "<b64 jpeg>", "mask": "<b64 png, white=erase>"}}
Output: {"image": "<b64 jpeg>", "tier": ..., "ms": ...}

Erase = LaMa at full crop resolution (no 512 squash), composited
back with a feather so pixels outside the mask stay untouched.
Tier differences: crop context + feather + optional SDXL pass
for prompt-driven replace (v1/v4) when KLASA_SDXL=1.
"""
import base64, io, os, time
import numpy as np
from PIL import Image, ImageFilter
import runpod

_lama = None
_sdxl = None

TIERS = {
    "v1": {"pad": 0.9, "feather": 6, "sdxl": True,  "steps": 28},
    "v2": {"pad": 0.6, "feather": 4, "sdxl": False, "steps": 0},
    "v3": {"pad": 0.75, "feather": 5, "sdxl": False, "steps": 0},
    "v4": {"pad": 0.5, "feather": 4, "sdxl": True,  "steps": 16},
    "r5": {"pad": 0.8, "feather": 3, "sdxl": False, "steps": 0},
}

def get_lama():
    global _lama
    if _lama is None:
        from simple_lama_inpainting import SimpleLama
        _lama = SimpleLama()
    return _lama

def get_sdxl():
    global _sdxl
    if _sdxl is None:
        import torch
        from diffusers import AutoPipelineForInpainting
        _sdxl = AutoPipelineForInpainting.from_pretrained(
            "diffusers/stable-diffusion-xl-1.0-inpainting-0.1",
            torch_dtype=torch.float16, variant="fp16").to("cuda")
    return _sdxl

_gen = None
def get_gen():
    global _gen
    if _gen is None:
        import torch
        from diffusers import AutoPipelineForText2Image
        _gen = AutoPipelineForText2Image.from_pretrained("stabilityai/stable-diffusion-xl-base-1.0", torch_dtype=torch.float16, variant="fp16").to("cuda")
    return _gen

def b64_to_img(s):
    return Image.open(io.BytesIO(base64.b64decode(s))).convert("RGB")

def img_to_b64(img, fmt="JPEG", q=95):
    buf = io.BytesIO()
    img.save(buf, fmt, quality=q)
    return base64.b64encode(buf.getvalue()).decode()

def handler(job):
    t0 = time.time()
    inp = job["input"]
    if inp.get("mode") == "generate":
        pipe = get_gen()
        out = pipe(prompt=inp.get("prompt", ""), num_inference_steps=28, guidance_scale=7.0, width=int(inp.get("width", 768)), height=int(inp.get("height", 768))).images[0]
        return {"image": img_to_b64(out.convert("RGB")), "ms": int((time.time() - t0) * 1000)}
    tier = TIERS.get(inp.get("tier", "v1"), TIERS["v1"])
    prompt = (inp.get("prompt") or "").strip()
    img = b64_to_img(inp["image"])
    mask = Image.open(io.BytesIO(base64.b64decode(inp["mask"]))).convert("L")
    if mask.size != img.size:
        mask = mask.resize(img.size, Image.NEAREST)
    mask = mask.point(lambda v: 255 if v > 105 else 0)

    # Dilate mask a little: swallow edge halo + contact shadow.
    dil = max(3, min(12, int(min(img.size) * 0.006)))
    mask_d = mask.filter(ImageFilter.MaxFilter(dil * 2 + 1))

    bbox = mask_d.getbbox()
    if not bbox:
        return {"error": "empty mask"}
    pad = int(max(bbox[2] - bbox[0], bbox[3] - bbox[1]) * tier["pad"])
    box = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
           min(img.width, bbox[2] + pad), min(img.height, bbox[3] + pad))
    # Square crop, edge-replicated by PIL crop + paste on padded canvas.
    side = max(box[2] - box[0], box[3] - box[1])
    cx, cy = (box[0] + box[2]) // 2, (box[1] + box[3]) // 2
    x0, y0 = cx - side // 2, cy - side // 2
    crop = Image.new("RGB", (side, side))
    crop.paste(img, (-x0, -y0))
    crop_mask = Image.new("L", (side, side), 0)
    crop_mask.paste(mask_d, (-x0, -y0))

    # Large mask: LaMa alone guesses; SDXL knows. Auto-prompt it.
    mask_frac = sum(1 for v in mask.getdata() if v) / float(mask.width * mask.height)
    if tier["sdxl"] and not prompt and mask_frac > 0.12:
        prompt = ("seamless continuation of the surrounding scene, "
                  "matching fabric texture, natural shading and seams, "
                  "photorealistic, no object")
    if tier["sdxl"] and prompt and os.environ.get("KLASA_SDXL", "1") == "1":
        pipe = get_sdxl()
        work = crop.resize((1024, 1024), Image.LANCZOS)
        work_mask = crop_mask.resize((1024, 1024), Image.NEAREST)
        out = pipe(prompt=prompt, image=work, mask_image=work_mask,
                   num_inference_steps=tier["steps"],
                   guidance_scale=7.5).images[0]
        filled = out.resize((side, side), Image.LANCZOS)
    else:
        filled = get_lama()(crop, crop_mask).convert("RGB")

    if filled.size != crop.size:
        filled = filled.resize(crop.size, Image.LANCZOS)
    # Feathered composite: outside mask+feather = original pixels.
    alpha = crop_mask.filter(ImageFilter.GaussianBlur(tier["feather"]))
    result = img.copy()
    region = Image.composite(filled, crop, alpha)
    result.paste(region.crop((max(0, -x0), max(0, -y0),
                              side - max(0, x0 + side - img.width),
                              side - max(0, y0 + side - img.height))),
                 (max(0, x0), max(0, y0)))
    return {"image": img_to_b64(result), "tier": inp.get("tier", "v1"),
            "ms": int((time.time() - t0) * 1000)}

print("klasa worker starting", flush=True)
runpod.serverless.start({"handler": handler})
