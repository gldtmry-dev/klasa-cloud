FROM runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Pre-download LaMa weights into the image (no cold-start download)
RUN python -c "from simple_lama_inpainting import SimpleLama; SimpleLama()"
RUN HF_HUB_DISABLE_XET=1 python -c "from huggingface_hub import snapshot_download; snapshot_download('stabilityai/stable-diffusion-xl-base-1.0', allow_patterns=['*.json','*.txt','*fp16*','tokenizer*','scheduler/*','text_encoder/*','text_encoder_2/*','unet/*','vae/*'])"
COPY handler.py .
ENTRYPOINT []
CMD ["python", "-u", "handler.py"]
