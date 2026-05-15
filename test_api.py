#!/usr/bin/env python3
"""
ComfyUI Wan2.2 Animate — RunPod Serverless API Test Client

Usage:
    python test_api.py <input_image_path> [--output output.mp4] [--workflow workflow_api.json]

Requirements:
    pip install requests

Environment variables:
    RUNPOD_API_KEY — your RunPod API key (required)
"""

import argparse
import base64
import json
import os
import sys
import time

import requests

# ──────────────────────────────────────────────
# Configuration
# ──────────────────────────────────────────────
RUNPOD_API_KEY = os.environ.get("RUNPOD_API_KEY", "")
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ENDPOINT_ID_FILE = os.path.join(SCRIPT_DIR, "endpoint_id.txt")
DEFAULT_WORKFLOW_FILE = os.path.join(SCRIPT_DIR, "workflow_api.json")
POLL_INTERVAL = 5  # seconds


def load_endpoint_id():
    """Load the endpoint ID from endpoint_id.txt."""
    if not os.path.exists(ENDPOINT_ID_FILE):
        print(f"❌ Endpoint ID file not found: {ENDPOINT_ID_FILE}")
        print("   Run Phase 5 first to create the endpoint, or manually create this file.")
        sys.exit(1)
    with open(ENDPOINT_ID_FILE, "r") as f:
        endpoint_id = f.read().strip()
    if not endpoint_id:
        print("❌ Endpoint ID file is empty.")
        sys.exit(1)
    return endpoint_id


def load_workflow(workflow_path):
    """Load the workflow JSON."""
    if not os.path.exists(workflow_path):
        print(f"❌ Workflow file not found: {workflow_path}")
        print("   Place your exported ComfyUI API workflow JSON at this path.")
        sys.exit(1)
    with open(workflow_path, "r") as f:
        return json.load(f)


def encode_image(image_path):
    """Read and base64-encode an image file."""
    if not os.path.exists(image_path):
        print(f"❌ Input image not found: {image_path}")
        sys.exit(1)
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


def submit_job(endpoint_id, workflow, image_b64):
    """Submit a job to the RunPod serverless endpoint."""
    url = f"https://api.runpod.ai/v2/{endpoint_id}/run"
    headers = {
        "Authorization": f"Bearer {RUNPOD_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "input": {
            "workflow": workflow,
            "images": [
                {
                    "name": "input.png",
                    "image": image_b64,
                }
            ],
        }
    }

    print(f"📤 Submitting job to endpoint {endpoint_id}...")
    response = requests.post(url, json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()

    job_id = data.get("id")
    if not job_id:
        print(f"❌ No job ID in response: {data}")
        sys.exit(1)

    print(f"   ✅ Job submitted: {job_id}")
    return job_id


def poll_status(endpoint_id, job_id):
    """Poll job status until completion or failure."""
    url = f"https://api.runpod.ai/v2/{endpoint_id}/status/{job_id}"
    headers = {"Authorization": f"Bearer {RUNPOD_API_KEY}"}

    start_time = time.time()
    last_status = None

    while True:
        try:
            response = requests.get(url, headers=headers, timeout=15)
            response.raise_for_status()
            data = response.json()
        except requests.RequestException as e:
            print(f"   ⚠️  Poll error: {e}, retrying...")
            time.sleep(POLL_INTERVAL)
            continue

        status = data.get("status", "UNKNOWN")
        elapsed = time.time() - start_time

        if status != last_status:
            print(f"   [{elapsed:6.1f}s] Status: {status}")
            last_status = status

        if status == "COMPLETED":
            print(f"\n🎉 Job completed in {elapsed:.1f}s")
            return data

        if status in ("FAILED", "CANCELLED", "TIMED_OUT"):
            print(f"\n❌ Job {status} after {elapsed:.1f}s")
            error = data.get("error")
            if error:
                print(f"   Error: {error}")
            # Print full output for debugging
            output = data.get("output")
            if output:
                print(f"   Output: {json.dumps(output, indent=2)}")
            sys.exit(1)

        time.sleep(POLL_INTERVAL)


def download_output(data, output_path):
    """Download the output video from the S3 URL in the response."""
    output = data.get("output", {})

    # The worker-comfyui returns output in various formats.
    # Try to find the video URL.
    video_url = None

    # Format 1: output.images[*].data (presigned S3/R2 URL)
    if isinstance(output, dict):
        images = output.get("images", [])
        for img in images:
            url = img.get("data") or img.get("url")
            if url and url.startswith("http"):
                video_url = url
                break

    # Format 2: output.message (direct URL string)
    if not video_url and isinstance(output, dict):
        message = output.get("message")
        if message and message.startswith("http"):
            video_url = message

    # Format 3: output is a string URL
    if not video_url and isinstance(output, str) and output.startswith("http"):
        video_url = output

    if not video_url:
        print("⚠️  Could not find a download URL in the output.")
        print(f"   Raw output: {json.dumps(output, indent=2)}")
        return

    print(f"📥 Downloading output from:\n   {video_url[:100]}...")
    response = requests.get(video_url, stream=True, timeout=120)
    response.raise_for_status()

    with open(output_path, "wb") as f:
        for chunk in response.iter_content(chunk_size=8192):
            f.write(chunk)

    file_size = os.path.getsize(output_path)
    print(f"   ✅ Saved to: {output_path} ({file_size / 1024:.1f} KB)")
    return video_url


def main():
    parser = argparse.ArgumentParser(
        description="Submit a video generation job to the ComfyUI RunPod endpoint"
    )
    parser.add_argument("input_image", help="Path to the input image (PNG/JPG)")
    parser.add_argument(
        "--output", "-o", default="output.mp4", help="Output video path (default: output.mp4)"
    )
    parser.add_argument(
        "--workflow",
        "-w",
        default=DEFAULT_WORKFLOW_FILE,
        help=f"Workflow JSON path (default: {DEFAULT_WORKFLOW_FILE})",
    )
    args = parser.parse_args()

    # Validate API key
    if not RUNPOD_API_KEY:
        print("❌ RUNPOD_API_KEY environment variable not set.")
        print("   export RUNPOD_API_KEY='rpa_...'")
        sys.exit(1)

    # Load configuration
    endpoint_id = load_endpoint_id()
    workflow = load_workflow(args.workflow)
    image_b64 = encode_image(args.input_image)

    print(f"🖼️  Input image: {args.input_image}")
    print(f"📄 Workflow: {args.workflow}")
    print(f"🎯 Endpoint: {endpoint_id}")
    print(f"💾 Output: {args.output}")
    print()

    # Submit and poll
    start_time = time.time()
    job_id = submit_job(endpoint_id, workflow, image_b64)
    result = poll_status(endpoint_id, job_id)

    # Download output
    video_url = download_output(result, args.output)

    total_time = time.time() - start_time
    print()
    print("=" * 60)
    print(f"📊 Summary")
    print(f"   Total time:  {total_time:.1f}s")
    print(f"   Job ID:      {job_id}")
    print(f"   Output file: {args.output}")
    if video_url:
        print(f"   S3 URL:      {video_url[:80]}...")
    print("=" * 60)


if __name__ == "__main__":
    main()
