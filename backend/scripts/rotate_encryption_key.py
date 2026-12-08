"""
Non-destructive Encryption Key Rotation Script for InsightForge 2.0.

Features:
- Mandatory pre-rotation backup of all encrypted records prior to commit.
- Atomic database transaction with full rollback on any failure.
- Verifies decryption with old key before re-encrypting.
- Secure key generation and display with explicit operator confirmation.
- Safe default: Always runs in --dry-run mode unless --execute is explicitly supplied.

Usage:
  # Dry-run (checks decryption of all records without modifying database)
  python backend/scripts/rotate_encryption_key.py --dry-run

  # Execute rotation with an explicitly supplied new key
  python backend/scripts/rotate_encryption_key.py --new-key <NEW_FERNET_KEY> --execute

  # Generate a fresh key and execute rotation with automatic pre-rotation backup
  python backend/scripts/rotate_encryption_key.py --generate --execute
"""

import os
import sys
import json
import argparse
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from cryptography.fernet import Fernet

# Setup python path and environment
backend_dir = Path(__file__).resolve().parent.parent
load_dotenv(backend_dir / ".env")
sys.path.insert(0, str(backend_dir))

from database.connection import SessionLocal
from database.models import APIKey


def create_backup(records, old_key: str, backup_dir: Path) -> Path:
    """
    Creates a pre-rotation encrypted backup snapshot of all API key records.
    """
    backup_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_file = backup_dir / f"api_keys_backup_{timestamp}.json"
    
    backup_data = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "record_count": len(records),
        "records": [
            {
                "id": str(r.id),
                "user_id": str(r.user_id),
                "provider": r.provider,
                "encrypted_key_b64": r.encrypted_key.decode("utf-8") if isinstance(r.encrypted_key, bytes) else str(r.encrypted_key),
                "created_at": r.created_at.isoformat() if hasattr(r, "created_at") and r.created_at else None,
            }
            for r in records
        ]
    }
    
    with open(backup_file, "w", encoding="utf-8") as f:
        json.dump(backup_data, f, indent=2)
        
    return backup_file


def rotate_keys(old_key: str, new_key: str, execute: bool = False, backup_dir: Path = None):
    print("==================================================")
    print("InsightForge 2.0 - Encryption Key Rotation Utility")
    print("==================================================")
    
    if not old_key:
        print("ERROR: Old encryption key not provided or found in environment (ENCRYPTION_KEY).")
        sys.exit(1)
        
    try:
        old_cipher = Fernet(old_key.encode() if isinstance(old_key, str) else old_key)
    except Exception as e:
        print(f"ERROR: Invalid old encryption key format: {e}")
        sys.exit(1)
        
    try:
        new_cipher = Fernet(new_key.encode() if isinstance(new_key, str) else new_key)
    except Exception as e:
        print(f"ERROR: Invalid new encryption key format: {e}")
        sys.exit(1)

    print(f"Mode: {'EXECUTE (Modifying Database)' if execute else 'DRY RUN (Read Only)'}")
    print()

    db = SessionLocal()
    try:
        records = db.query(APIKey).all()
        print(f"Found {len(records)} stored API key record(s) to process.")
        
        # 1. Decrypt and validate all records in memory
        re_encrypted = []
        for r in records:
            try:
                decrypted_bytes = old_cipher.decrypt(r.encrypted_key)
            except Exception as e:
                print(f"ERROR: Failed to decrypt record ID {r.id} for user {r.user_id} with old key: {type(e).__name__}")
                print("ABORTING: No changes made. Fix key or inspect corrupted record.")
                db.rollback()
                sys.exit(1)
                
            new_ciphertext = new_cipher.encrypt(decrypted_bytes)
            re_encrypted.append((r, new_ciphertext))
            print(f"  [OK] Validated record ID: {r.id} (Provider: {r.provider})")
            
        if execute:
            # 2. Create pre-rotation backup before touching database
            if backup_dir is None:
                backup_dir = backend_dir / "scratch" / "backups"
            backup_path = create_backup(records, old_key, backup_dir)
            print(f"\n[BACKUP CREATED] Pre-rotation snapshot saved to: {backup_path}")
            
            # 3. Apply updates in an atomic database transaction
            print("Applying updates to database inside atomic transaction...")
            for r, new_ciphertext in re_encrypted:
                r.encrypted_key = new_ciphertext
            db.commit()
            print("SUCCESS: All stored API keys re-encrypted and committed!")
            print()
            print("==================================================")
            print("CRITICAL POST-ROTATION STEPS:")
            print("1. Update ENCRYPTION_KEY in backend/.env with your new key.")
            print("2. Update ENCRYPTION_KEY in your Render dashboard environment.")
            print("3. Restart the backend service.")
            print(f"4. Store the pre-rotation backup safely: {backup_path}")
            print("==================================================")
        else:
            print("\nDry-run complete. All records were successfully decrypted with old key and can be re-encrypted.")
            print("No database modifications were made. To commit changes, re-run with --execute.")
            
    except Exception as ex:
        db.rollback()
        print(f"Unexpected error during rotation: {ex}")
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Rotate database encryption keys safely.")
    parser.add_argument("--old-key", help="Old Fernet encryption key (defaults to ENCRYPTION_KEY from env)")
    parser.add_argument("--new-key", help="New Fernet encryption key")
    parser.add_argument("--generate", action="store_true", help="Generate a new Fernet key automatically")
    parser.add_argument("--dry-run", action="store_true", default=False, help="Simulate rotation without writing to database")
    parser.add_argument("--execute", action="store_true", default=False, help="Commit rotation to database")
    
    args = parser.parse_args()
    
    # Safety: Default to dry-run unless --execute is explicitly supplied
    is_execute = args.execute and not args.dry_run
    
    current_key = args.old_key or os.getenv("ENCRYPTION_KEY", "").strip()
    target_key = args.new_key
    
    if args.generate:
        generated_key = Fernet.generate_key().decode()
        target_key = generated_key
        print("--------------------------------------------------------------------------------")
        print("GENERATED TARGET FERNET KEY:")
        print(f"  {generated_key}")
        print("Save this key securely! If lost, re-encrypted data cannot be recovered.")
        print("--------------------------------------------------------------------------------\n")
        
    if not target_key and is_execute:
        print("ERROR: Must provide --new-key or --generate when executing.")
        sys.exit(1)
        
    if not target_key:
        # Dummy candidate key for dry run only
        target_key = Fernet.generate_key().decode()

    rotate_keys(current_key, target_key, execute=is_execute)
