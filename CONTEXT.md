# Project context: ComfyUI Wan2.2 Animate → RunPod Serverless API

## Goal
Deploy a ComfyUI workflow as a serverless API on RunPod that can handle up to 50 concurrent video generation requests. Output videos go to Cloudflare R2 and are returned as URLs in the API response.

## Architecture
```
Client app
→ POST /run with workflow JSON + base64 input image
→ RunPod Serverless Endpoint
→ spawns worker (uses custom Docker image from Docker Hub)
→ worker mounts the network volume at /runpod-volume (read-only by default)
→ ComfyUI processes the workflow
→ output video uploaded to Cloudflare R2 (S3-compatible)
→ response returns the R2 URL
```

## Volume contents

Network volume mounts at `/runpod-volume` on serverless workers. Layout:
```
/runpod-volume/ComfyUI/
├── models/
│   ├── diffusion_models/
│   │   └── Wan2_2-Animate-14B_fp8_scaled_e4m3fn_KJ_v2.safetensors  (17 GB)
│   ├── text_encoders/
│   │   └── umt5_xxl_fp8_e4m3fn_scaled.safetensors  (6.3 GB)
│   ├── clip_vision/
│   │   └── clip_vision_h.safetensors  (1.2 GB)
│   ├── vae/
│   │   └── wan_2.1_vae.safetensors  (242 MB)
│   ├── loras/
│   │   ├── Wan21_PusaV1_LoRA_14B_rank512_bf16.safetensors  (4.6 GB)
│   │   ├── lightx2v_I2V_14B_480p_cfg_step_distill_rank256_bf16.safetensors  (2.8 GB)
│   │   ├── wan2.2_i2v_lightx2v_4steps_lora_v1_high_noise.safetensors  (1.2 GB)
│   │   └── Wan2.2-Fun-A14B-InP-low-noise-HPS2.1.safetensors  (819 MB)
│   └── detection/
│       ├── vitpose_h_wholebody_data.bin  (2.4 GB)
│       ├── vitpose_h_wholebody_model.onnx  (411 KB)
│       └── yolov10m.onnx  (59 MB)
└── custom_nodes/
    ├── ComfyUI-WanVideoWrapper
    ├── ComfyUI-WanAnimatePreprocess
    ├── ComfyUI-VideoHelperSuite
    ├── ComfyUI-KJNodes
    └── comfyui-teskors-utils
```

## Key constraints

- **Worker image is `runpod/worker-comfyui:5.8.5-base`** (latest as of 2026-05-15)
- **Custom nodes need Python deps installed at build time.** Baked into the Dockerfile.
- **Mac M2 host.** No local Docker — using GitHub Actions for builds.
- **GPU target: L40 (48 GB).** Fall back to A40 if L40 unavailable.
- **Datacenter must match the network volume's datacenter.**
- **Video output is too large for API response body.** Must use R2 (S3-compatible).
