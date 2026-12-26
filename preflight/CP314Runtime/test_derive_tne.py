"""Portable recipe tests; no binary build, execution, or packaging."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
import tempfile
import unittest

from derive_tne import edit_bytes, inventory_digest, row, safe_path, sha, runtime_source_file
from pack_tne import reviewed_inventory


class TestCP314Preflight(unittest.TestCase):
    def test_exact_import_edit(self):
        old=b"msvcp140-abcdef.dll"
        new=b"msvcp140.dll"
        data=b"prefix"+old+b"\0suffix"
        expected=b"prefix"+new.ljust(len(old),b"\0")+b"\0suffix"
        edit={"before_sha256":sha(data),"after_sha256":sha(expected),
              "time_date_stamp":0,"security_directory_size":0,"bound_import_directory_size":0,
              "import_name_offset":6,"old_import":old.decode(),"target_import":new.decode()}
        self.assertEqual(edit_bytes(data,edit),expected)
        for change in ({"security_directory_size":1},{"after_sha256":"0"*64},{"import_name_offset":5}):
            with self.assertRaises(ValueError):
                edit_bytes(data,dict(edit,**change))

    def test_paths(self):
        for name in ("../x","/x","a/../x","a//x","a/NUL.txt","a/COM1","a. ","a\\b"):
            with self.subTest(name=name),self.assertRaises(ValueError):
                safe_path(name)
        self.assertEqual(safe_path("_internal/one.dll"),"_internal/one.dll")

    def test_pip_record_paths(self):
        class Item:
            def __init__(self, name, data):
                self.name = name
                self.hash = SimpleNamespace(mode="sha256", value=base64.urlsafe_b64encode(
                    hashlib.sha256(data).digest()).rstrip(b"=").decode("ascii"))
                self.size = len(data)
            def as_posix(self):
                return self.name
            def __fspath__(self):
                return self.name

        with tempfile.TemporaryDirectory() as temp:
            prefix=Path(temp).resolve()/"venv"
            site=prefix/"Lib"/"site-packages"
            scripts=prefix/"Scripts"
            site.mkdir(parents=True)
            scripts.mkdir()
            b=b"print('synthetic')"
            (scripts/"example.py").write_bytes(b)
            (site/"module.py").write_bytes(b)
            dist=SimpleNamespace(locate_file=lambda item:site.joinpath(*PurePosixPath(item).parts))
            rel, actual, verified=runtime_source_file(dist,Item("../../Scripts/example.py",b),
                                                        prefix,{site},"test")
            self.assertEqual(actual,scripts/"example.py")
            self.assertEqual(verified,b)
            self.assertIsNone(runtime_source_file(dist,Item("module.py",b),prefix,{site},"test")[2])
            for bad in ("../../../outside.py","pkg/../../escape.py","C:/outside.py","../../Scripts/no.py"):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    runtime_source_file(dist,Item(bad,b),prefix,{site},"test")
            with self.assertRaises(ValueError):
                runtime_source_file(dist,Item("../../Scripts/example.py",b"changed"),prefix,{site},"test")

    def test_exact_native_inventory(self):
        native={"TensorNetworkEditor.exe":row("TensorNetworkEditor.exe",b"entry")}
        plan={"expected_native_only_inventory_sha256":inventory_digest(native),
              "expected_native_only_count":1}
        good=[*native.values(),row("licenses/app/LICENSE",b"text")]
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/"inventory.json"
            def write(rows):
                path.write_bytes(json.dumps(rows).encode())
                return sha(path.read_bytes())
            assert reviewed_inventory(path,write(good),plan)
            for bad in (good[1:],good+[good[0]],good+[row("extra.dll",b"x")],
                        [row("TensorNetworkEditor.exe",b"other"),good[1]]):
                with self.assertRaises(ValueError):
                    reviewed_inventory(path,write(bad),plan)
            with self.assertRaises(ValueError):
                reviewed_inventory(path,"0"*64,plan)


if __name__=="__main__":unittest.main()
