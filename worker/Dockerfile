FROM runpod/pytorch:2.4.0-py3.11-cuda12.4.1-devel-ubuntu22.04
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Pre-download LaMa weights into the image (no cold-start download)
RUN python -c "from simple_lama_inpainting import SimpleLama; SimpleLama()"
COPY handler.py .
ENTRYPOINT []
CMD ["python", "-u", "handler.py"]
