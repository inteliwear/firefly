import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]
TOOLS=ROOT/'arduino/hardware/firefly/runtime/tools'
sys.path.insert(0,str(TOOLS))
spec=importlib.util.spec_from_file_location('uf2_upload',TOOLS/'upload.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
IDENTITY=b'UF2 Bootloader FireFLY Runtime 0.2.0\r\nModel: FireFLY CH32X035F8U6\r\nBoard-ID: CH32X035-FireFLY-castellated-v1\r\n'
class UF2Tests(unittest.TestCase):
    def test_real_arduino_output_and_rejections(self):
        data=(ROOT/'.build/arduino-uf2/USBSerial/USBSerial.ino.uf2').read_bytes();u.validate(data)
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            with self.assertRaises(OSError):u.upload(data,root)
            (root/'INFO_UF2.TXT').write_bytes(IDENTITY);u.upload(data,root)
            self.assertEqual((root/'Sketch.uf2').read_bytes(),data)
            for offset in [0,8,12,24,28,32,288,508]:
                corrupt=bytearray(data);corrupt[offset]^=1
                with self.assertRaises(ValueError):u.upload(bytes(corrupt),root)
                self.assertEqual((root/'Sketch.uf2').read_bytes(),data)
            (root/'INFO_UF2.TXT').write_bytes(b'Unrelated board')
            with self.assertRaises(ValueError):u.upload(data,root)
            (root/'INFO_UF2.TXT').write_bytes(IDENTITY)
            (root/'Sketch.uf2').unlink();(root/'Sketch.uf2').symlink_to(root/'INFO_UF2.TXT')
            with self.assertRaises(ValueError):u.upload(data,root)
            self.assertEqual((root/'INFO_UF2.TXT').read_bytes(),IDENTITY)
    def test_installed_core_matches_runtime_sdk(self):
        core=ROOT/'arduino/hardware/firefly/runtime/cores/firefly'
        self.assertEqual((core/'Arduino.h').read_text(),(ROOT/'firmware/sdk/Arduino.h').read_text().replace('../runtime/abi.h','abi.h'))
        self.assertEqual((core/'abi.h').read_bytes(),(ROOT/'firmware/runtime/abi.h').read_bytes())
        self.assertEqual((core/'app.ld').read_bytes(),(ROOT/'firmware/sdk/app.ld').read_bytes())
        self.assertEqual((TOOLS/'uf2.py').read_bytes(),(ROOT/'firmware/tools/uf2.py').read_bytes())
if __name__=='__main__':unittest.main()
