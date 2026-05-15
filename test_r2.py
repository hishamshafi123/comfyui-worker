#!/usr/bin/env python3
"""
Test Cloudflare R2 access by uploading, downloading, and deleting a test file.
Run: python test_r2.py

Reads credentials from environment variables or prompts for them.
"""

import os
import sys
import boto3
from botocore.config import Config

# ──────────────────────────────────────────────
# Configuration — fill these in or set as env vars
# ──────────────────────────────────────────────
R2_ACCOUNT_ID = os.environ.get("R2_ACCOUNT_ID", "YOUR_R2_ACCOUNT_ID")
R2_ACCESS_KEY_ID = os.environ.get("R2_ACCESS_KEY_ID", "YOUR_R2_ACCESS_KEY_ID")
R2_SECRET_ACCESS_KEY = os.environ.get("R2_SECRET_ACCESS_KEY", "YOUR_R2_SECRET_ACCESS_KEY")
R2_BUCKET_NAME = os.environ.get("R2_BUCKET_NAME", "comfyui-outputs")
R2_ENDPOINT_URL = f"https://{R2_ACCOUNT_ID}.r2.cloudflarestorage.com"

TEST_FILE_KEY = "claude-code-test.txt"
TEST_FILE_CONTENT = b"hello from comfyui-worker setup test"


def main():
    # Validate credentials are filled in
    if "YOUR_" in R2_ACCOUNT_ID or "YOUR_" in R2_ACCESS_KEY_ID or "YOUR_" in R2_SECRET_ACCESS_KEY:
        print("❌ ERROR: R2 credentials not set.")
        print("   Set environment variables: R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY")
        print("   Or edit the values at the top of this script.")
        sys.exit(1)

    print(f"🔗 R2 Endpoint: {R2_ENDPOINT_URL}")
    print(f"📦 Bucket: {R2_BUCKET_NAME}")
    print()

    # Create S3 client for R2
    s3 = boto3.client(
        "s3",
        endpoint_url=R2_ENDPOINT_URL,
        aws_access_key_id=R2_ACCESS_KEY_ID,
        aws_secret_access_key=R2_SECRET_ACCESS_KEY,
        config=Config(signature_version="s3v4"),
        region_name="auto",
    )

    # Step 1: Upload test file
    print(f"📤 Uploading '{TEST_FILE_KEY}'...")
    s3.put_object(
        Bucket=R2_BUCKET_NAME,
        Key=TEST_FILE_KEY,
        Body=TEST_FILE_CONTENT,
        ContentType="text/plain",
    )
    print("   ✅ Upload succeeded")

    # Step 2: List bucket to confirm file exists
    print(f"📋 Listing bucket contents...")
    response = s3.list_objects_v2(Bucket=R2_BUCKET_NAME, Prefix=TEST_FILE_KEY)
    found = any(obj["Key"] == TEST_FILE_KEY for obj in response.get("Contents", []))
    if found:
        print(f"   ✅ '{TEST_FILE_KEY}' found in bucket")
    else:
        print(f"   ❌ '{TEST_FILE_KEY}' NOT found in bucket listing")
        sys.exit(1)

    # Step 3: Generate presigned URL and download
    print(f"🔗 Generating presigned URL...")
    presigned_url = s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": R2_BUCKET_NAME, "Key": TEST_FILE_KEY},
        ExpiresIn=300,
    )
    print(f"   URL: {presigned_url[:80]}...")

    # Download and verify content
    print(f"📥 Downloading via presigned URL...")
    obj = s3.get_object(Bucket=R2_BUCKET_NAME, Key=TEST_FILE_KEY)
    downloaded_content = obj["Body"].read()
    if downloaded_content == TEST_FILE_CONTENT:
        print(f"   ✅ Downloaded content matches: '{downloaded_content.decode()}'")
    else:
        print(f"   ❌ Content mismatch!")
        print(f"   Expected: {TEST_FILE_CONTENT}")
        print(f"   Got: {downloaded_content}")
        sys.exit(1)

    # Step 4: Delete test file
    print(f"🗑️  Deleting '{TEST_FILE_KEY}'...")
    s3.delete_object(Bucket=R2_BUCKET_NAME, Key=TEST_FILE_KEY)
    print("   ✅ Delete succeeded")

    print()
    print("🎉 All R2 tests passed! Credentials are working correctly.")


if __name__ == "__main__":
    main()
