"""Host-only checks; subprocess is mocked, so no hardware is accessed."""
import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('firefly_upload', Path(__file__).resolve().parents[1] / 'hardware/firefly/ch32/tools/upload.py')
upload = importlib.util.module_from_spec(spec)
spec.loader.exec_module(upload)

class UploadTests(unittest.TestCase):
    def call(self, results, timeout=12):
        with patch.object(upload.subprocess, 'run', side_effect=results) as runner, patch.object(upload.time, 'sleep'), contextlib.redirect_stdout(io.StringIO()):
            code = upload.upload('fake-wchisp', 'fake.elf', timeout)
        return code, runner.call_count
    def test_waits_for_enumeration_then_uploads(self):
        missing = subprocess.CompletedProcess([], 1, 'No WCH ISP USB device found(4348:55e0 or 1a86:55e0 device not found at index #0)')
        ok = subprocess.CompletedProcess([], 0, 'Flash verified')
        self.assertEqual(self.call([missing, missing, ok]), (0, 3))
    def test_flash_failure_is_never_retried(self):
        fail = subprocess.CompletedProcess([], 1, 'Erase succeeded; verification failed')
        self.assertEqual(self.call([fail]), (1, 1))
    def test_missing_device_timeout(self):
        missing = subprocess.CompletedProcess([], 1, 'No WCH ISP USB device found')
        self.assertEqual(self.call([missing], timeout=0), (1, 1))

if __name__ == '__main__': unittest.main()
