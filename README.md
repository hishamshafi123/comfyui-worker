# ComfyUI Wan2.2 Animate — RunPod Serverless API

Generate animated videos from images using Wan2.2 Animate 14B, deployed as a serverless API on RunPod.

## Quick Start

### Submit a job (curl)
```bash
curl -X POST "https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/run" \
  -H "Authorization: Bearer YOUR_RUNPOD_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "input": {
      "workflow": <WORKFLOW_JSON>,
      "images": [{"name": "input.png", "image": "<BASE64_IMAGE>"}]
    }
  }'
```

### Submit a job (Python)
```bash
export RUNPOD_API_KEY='rpa_...'
python test_api.py test_input.png --output my_video.mp4
```

### Check job status
```bash
curl "https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/status/JOB_ID" \
  -H "Authorization: Bearer YOUR_RUNPOD_API_KEY"
```

## Setup

See `SECRETS.md` for credentials template (never commit this file).

### Environment Variables
```bash
export RUNPOD_API_KEY='rpa_...'
export DOCKERHUB_USERNAME='your_username'
export RUNPOD_VOLUME_ID='vol_...'
export RUNPOD_DATACENTER='EU-RO-1'
export R2_ACCOUNT_ID='...'
export R2_ACCESS_KEY_ID='...'
export R2_SECRET_ACCESS_KEY='...'
```

## Files

| File | Purpose |
|------|---------|
| `Dockerfile` | Custom worker image (base + deps + symlinks) |
| `test_r2.py` | Verify Cloudflare R2 credentials |
| `create_endpoint.py` | Create the RunPod serverless endpoint |
| `test_api.py` | Submit jobs and download outputs |
| `workflow_api.json` | ComfyUI workflow (you provide this) |
| `endpoint_id.txt` | Created by `create_endpoint.py` |

## Updating the Docker Image

1. Edit `Dockerfile` with your changes
2. Update the version tag in `.github/workflows/build.yml`
3. Push to `main` — GitHub Actions builds and pushes automatically
4. Update the endpoint to use the new image tag via RunPod dashboard or API

## Cost Estimate

- **L40 (48GB)**: ~$0.76/hr → ~$0.13–0.25 per video (at 10–20 min generation)
- **A40 (48GB)**: ~$0.64/hr → ~$0.11–0.21 per video
- **Cold start**: 60–120s (downloading image + loading model)
- **Warm generation**: 120–300s (depending on video length/resolution)
- **Active Workers = 0** means no cost when idle

## Monitoring

- RunPod Dashboard: https://www.runpod.io/console/serverless
- Job logs: visible per-job in the dashboard
- R2 outputs: browse at https://dash.cloudflare.com → R2 → comfyui-outputs
