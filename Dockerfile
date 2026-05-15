# Custom ComfyUI worker for Wan2.2 Animate on RunPod Serverless
# Base image: latest worker-comfyui release
FROM runpod/worker-comfyui:5.8.5-base

# Remove default models and custom_nodes directories from the base image,
# then create symlinks to the network volume where our models live.
# The network volume mounts at /runpod-volume on serverless workers.
RUN rm -rf /comfyui/models /comfyui/custom_nodes && \
    ln -sf /runpod-volume/ComfyUI/models /comfyui/models && \
    ln -sf /runpod-volume/ComfyUI/custom_nodes /comfyui/custom_nodes

# Install Python dependencies required by our custom nodes.
# These must be baked in — the base image doesn't run pip on startup.
RUN pip install --no-cache-dir \
    diffusers>=0.30 \
    transformers>=4.45 \
    onnxruntime-gpu \
    opencv-python-headless \
    color-matcher \
    matplotlib \
    imageio-ffmpeg \
    decord \
    einops \
    sentencepiece \
    ftfy \
    moviepy
