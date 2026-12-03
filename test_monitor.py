
import hashlib
import tempfile
import unittest
from pathlib import Path


from monitor import calculate_hash, compare_files, preserve_hashes



class TestFileIntegrityMonitor(unittest.TestCase):




    def test_hash_matches_expected_value(self):
        with tempfile.TemporaryDirectory() as folder:
            file_path = Path(folder) / "sample.txt"
            content = b"Cybersecurity test file"
            file_path.write_bytes(content)

            expected = hashlib.sha256(content).hexdigest()
            actual = calculate_hash(file_path)

            self.assertEqual(actual, expected)

    def test_hash_changes_when_file_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            file_path = Path(folder) / "sample.txt"

            file_path.write_text("Original content")
            original_hash = calculate_hash(file_path)

            file_path.write_text("Modified content")
            modified_hash = calculate_hash(file_path)

            self.assertNotEqual(original_hash, modified_hash)



    def test_modified_file_detection(self):
        from unittest.mock import patch

        previous = {
            "password_policy.txt": "old_hash"
        }

        current = {
            "password_policy.txt": "new_hash"
        }

        with patch("monitor.report_alert") as mock_alert:
            compare_files(previous, current, set())

        mock_alert.assert_called_once_with(
            "ALERT: File modified: password_policy.txt"
        )

    def test_added_file_detection(self):
        from unittest.mock import patch

        previous = {"password_policy.txt": "hash123"}

        current = {
            "password_policy.txt": "hash123",
            "network_settings.txt": "hash456"
        }

        with patch("monitor.report_alert") as mock_alert:
            compare_files(previous, current, set())

        mock_alert.assert_called_once_with(
            "ALERT: File added: network_settings.txt"
        )

    def test_deleted_file_detection(self):
        from unittest.mock import patch

        previous = {
            "password_policy.txt": "hash123",
            "network_settings.txt": "hash456"
        }

        current = {"password_policy.txt": "hash123"}

        with patch("monitor.report_alert") as mock_alert:
            compare_files(previous, current, set())

        mock_alert.assert_called_once_with(
            "ALERT: File deleted: network_settings.txt"
        )

    def test_unreadable_file_not_deleted(self):
        from unittest.mock import patch

        previous = {"system_config.txt": "hash123"}
        current = {}
        unreadable = {"system_config.txt"}

        with patch("monitor.report_alert") as mock_alert:
            compare_files(previous, current, unreadable)

        mock_alert.assert_not_called()

    def test_preserve_unreadable_file_hash(self):
        previous = {"system_config.txt": "hash123"}
        current = {}
        unreadable = {"system_config.txt"}

        result = preserve_hashes(
            previous, current, unreadable
        )

        self.assertEqual(result, previous)





if __name__ == "__main__":
    unittest.main()
