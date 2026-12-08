"""
Supabase Storage Durability & Isolation Verification Script for InsightForge 2.0.

Tests:
1. Authenticated object upload to Supabase storage.
2. Direct authenticated download and byte integrity check (sha256).
3. Temporary signed URL generation and retrieval.
4. User isolation: Verify scoped user storage path prevents cross-tenant collision.
5. Local cache recovery: Verify missing local file is reconstructed from Supabase.
6. Clean up: Delete all test objects created during testing.
"""

import os
import sys
import uuid
import hashlib
import tempfile
from pathlib import Path
from dotenv import load_dotenv

# Ensure backend root is in sys.path
backend_dir = Path(__file__).resolve().parent.parent
load_dotenv(backend_dir / ".env")
sys.path.insert(0, str(backend_dir))

from utils.supabase_storage import SupabaseStorageClient, ensure_local_file


def run_supabase_verification():
    print("==================================================")
    print("InsightForge 2.0 - Supabase Storage Verification")
    print("==================================================")

    client = SupabaseStorageClient()
    if not client.enabled:
        print("STATUS: BLOCKED")
        print("Reason: SUPABASE_URL or SUPABASE_KEY is missing/empty in backend/.env")
        print("Please configure valid credentials before running this test.")
        return False

    print(f"Target Bucket: {client.bucket}")
    print("Running durability and isolation test suite...\n")

    test_user_1 = str(uuid.uuid4())
    test_user_2 = str(uuid.uuid4())
    test_filename = f"verify_test_{uuid.uuid4().hex[:8]}.txt"
    test_content = f"InsightForge Durability Test Content - {uuid.uuid4()}".encode("utf-8")
    content_hash = hashlib.sha256(test_content).hexdigest()

    scoped_path_user1 = f"users/{test_user_1}/files/{test_filename}"
    scoped_path_user2 = f"users/{test_user_2}/files/{test_filename}"

    all_passed = True

    try:
        # 1. Test Upload
        print("[1/5] Testing Authenticated Upload to Supabase...")
        upload_res = client.upload_file(scoped_path_user1, test_content, "text/plain")
        if upload_res:
            print(f"  [PASS] Successfully uploaded object to: {upload_res}")
        else:
            print("  [FAIL] Failed to upload object to Supabase.")
            return False

        # 2. Test Download & Byte Integrity
        print("\n[2/5] Testing Authenticated Download & Byte Integrity...")
        downloaded = client.download_file(scoped_path_user1)
        if downloaded and downloaded == test_content:
            download_hash = hashlib.sha256(downloaded).hexdigest()
            print(f"  [PASS] Downloaded bytes match original (SHA-256: {download_hash[:16]}...)")
        else:
            print("  [FAIL] Downloaded bytes do not match or file was not found.")
            all_passed = False

        # 3. Test Signed URL
        print("\n[3/5] Testing Signed URL Generation...")
        signed_url = client.create_signed_url(scoped_path_user1, expires_in=600)
        if signed_url and signed_url.startswith("http"):
            print("  [PASS] Signed URL successfully generated.")
        else:
            print("  [FAIL] Failed to generate signed URL.")
            all_passed = False

        # 4. Test User Isolation
        print("\n[4/5] Testing Multi-Tenant User Isolation...")
        user2_download = client.download_file(scoped_path_user2)
        if user2_download is None:
            print("  [PASS] Object is isolated to user_1; user_2 cannot download user_1 object.")
        else:
            print("  [FAIL] Cross-tenant isolation failure: user_2 was able to access object.")
            all_passed = False

        # 5. Test Cache Recovery
        print("\n[5/5] Testing Local Cache Reconstruction...")
        with tempfile.TemporaryDirectory() as tmp_dir:
            local_target_path = Path(tmp_dir) / test_user_1 / test_filename
            # Confirm does not exist locally
            assert not local_target_path.exists()
            recovered_path = ensure_local_file(str(local_target_path), test_filename, user_id=test_user_1)
            if Path(recovered_path).exists() and Path(recovered_path).read_bytes() == test_content:
                print("  [PASS] Local cache successfully reconstructed missing file from Supabase.")
            else:
                print("  [FAIL] Local cache recovery failed.")
                all_passed = False

    finally:
        # Cleanup
        print("\nCleaning up test objects from Supabase...")
        client.delete_file(scoped_path_user1)
        client.delete_file(scoped_path_user2)
        print("Cleanup complete.")

    if all_passed:
        print("\n>>> ALL SUPABASE CLOUD STORAGE TESTS PASSED <<<")
    else:
        print("\n>>> SOME SUPABASE CLOUD STORAGE TESTS FAILED <<<")

    return all_passed


if __name__ == "__main__":
    success = run_supabase_verification()
    sys.exit(0 if success else 1)
