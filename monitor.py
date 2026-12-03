
import hashlib
import json
import time
import logging
import sys
from pathlib import Path

# ----------------------------------------
# FILE INTEGRITY MONITOR CONFIGURATION
# ----------------------------------------

BASE_DIR = Path(__file__).resolve().parent
MONITOR_DIR = BASE_DIR / "monitored_files"
BASELINE_FILE = BASE_DIR / "baseline.json"

logging.basicConfig(
    filename=BASE_DIR / "security.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# ----------------------------------------
# CALCULATE SHA-256 FILE HASH
# ----------------------------------------

def calculate_hash(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for chunk in iter(lambda: file.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


# ----------------------------------------
# SCAN MONITORED FILES
# ----------------------------------------

def scan_files():
    hashes = {}
    unreadable_files = set()

    try:
        paths = list(MONITOR_DIR.rglob("*"))
    except OSError as error:
        raise OSError(
            f"Cannot scan monitored directory: {error}"
        ) from error

    for file_path in paths:
        relative_path = str(
            file_path.relative_to(MONITOR_DIR)
        )

        try:
            if file_path.is_file():
                hashes[relative_path] = calculate_hash(file_path)

        except OSError as error:
            unreadable_files.add(relative_path)

            message = (
                f"ERROR: Cannot read {relative_path}: {error}"
            )
            print(message)
            logging.error(message)

    return hashes, unreadable_files


# ----------------------------------------
# RECORD SECURITY ALERTS
# ----------------------------------------

def report_alert(message):
    print(message, flush=True)
    logging.warning(message)


# ----------------------------------------
# COMPARE FILE SNAPSHOTS
# ----------------------------------------

def compare_files(previous, current, unreadable_files):
    previous_files = set(previous)
    current_files = set(current)

    # Detect newly added files
    for file in sorted(current_files - previous_files):
        report_alert(f"ALERT: File added: {file}")

    # Detect deleted files, excluding unreadable ones
    deleted_files = (
        previous_files - current_files - unreadable_files
    )

    for file in sorted(deleted_files):
        report_alert(f"ALERT: File deleted: {file}")

    # Detect modified files
    for file in sorted(previous_files & current_files):
        if previous[file] != current[file]:
            report_alert(f"ALERT: File modified: {file}")


# ----------------------------------------
# SAVE TRUSTED BASELINE
# ----------------------------------------

def save_baseline(hashes):
    with open(BASELINE_FILE, "w", encoding="utf-8") as file:
        json.dump(hashes, file, indent=4)


# ----------------------------------------
# LOAD TRUSTED BASELINE
# ----------------------------------------

def load_baseline():
    with open(BASELINE_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


# ----------------------------------------
# PRESERVE LAST KNOWN HASHES
# ----------------------------------------

def preserve_hashes(previous, current, unreadable_files):
    updated = current.copy()

    for file in unreadable_files:
        if file in previous:
            updated[file] = previous[file]

    return updated


# ----------------------------------------
# MAIN MONITORING PROGRAM
# ----------------------------------------

def main():
    if not MONITOR_DIR.is_dir():
        print("ERROR: monitored_files folder not found.")
        return

    # Create a trusted baseline when requested
    if len(sys.argv) > 1 and sys.argv[1] == "--init":
        try:
            hashes, unreadable = scan_files()

            if unreadable:
                print("ERROR: Baseline not created.")
                print("Some files could not be read.")
                return

            save_baseline(hashes)

            print(
                f"Baseline created for {len(hashes)} files."
            )

        except (OSError, ValueError) as error:
            print(f"ERROR: {error}")

        return

    # Check that a baseline exists
    if not BASELINE_FILE.exists():
        print("No baseline found.")
        print("Run: python monitor.py --init")
        return

    try:
        baseline = load_baseline()
        current, unreadable = scan_files()

    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"ERROR: Could not start monitor: {error}")
        return

    # Check for changes made while program was offline
    print("Checking files against saved baseline...")
    compare_files(baseline, current, unreadable)

    previous = preserve_hashes(
        baseline, current, unreadable
    )

    print("File Integrity Monitor started.")
    print("Checking every 3 seconds.")
    print("Press Ctrl+C to stop.")

    try:
        while True:
            time.sleep(3)

            try:
                current, unreadable = scan_files()

            except OSError as error:
                print(f"ERROR: Scan failed: {error}")
                logging.error("Scan failed: %s", error)
                continue

            compare_files(previous, current, unreadable)

            previous = preserve_hashes(
                previous, current, unreadable
            )

    except KeyboardInterrupt:
        print("\nMonitoring stopped.")


# ----------------------------------------
# START PROGRAM
# ----------------------------------------

if __name__ == "__main__":
    main()
