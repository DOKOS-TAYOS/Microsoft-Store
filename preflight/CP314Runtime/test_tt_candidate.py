"""Portable TT recipe checks, never invoke MakeAppx or run an application."""
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from derive_tne import file_sha
from collect_tt_notices import wheel_reader
from pack_tt import manifest,F,R
from derive_tt import PA_KEEP,PA_REMOVE


class TestTTRecipe(unittest.TestCase):
    def test_manifest(self):
        id={"name":"Test.TT","publisher":"CN=Test","display_name":"TransTools",
            "publisher_display_name":"Test","version":"1.0.0.0"}
        root=ET.fromstring(manifest(id));ns={"f":F,"r":R}
        self.assertEqual(root.find("f:Identity",ns).get("ProcessorArchitecture"),"x64")
        target=root.find("f:Dependencies/f:TargetDeviceFamily",ns)
        self.assertEqual(target.attrib,{"Name":"Windows.Desktop","MinVersion":"10.0.26100.0","MaxVersionTested":"10.0.26100.0"})
        self.assertEqual(root.find("f:Capabilities/f:DeviceCapability",ns).get("Name"),"microphone")
        self.assertEqual(root.find("f:Capabilities/r:Capability",ns).get("Name"),"runFullTrust")
        self.assertEqual({x.get("Language") for x in root.findall("f:Resources/f:Resource",ns)},{"en-us","es-es"})

    def test_exact_retained_wheel_notice(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);wheel=root/"example.whl"
            with zipfile.ZipFile(wheel,"w") as z:z.writestr("a/LICENSE","text")
            read=wheel_reader([root],{wheel.name:file_sha(wheel)})
            self.assertEqual(read(wheel.name,"a/LICENSE"),b"text")
            with self.assertRaises(ValueError):read(wheel.name,"../LICENSE")
            with self.assertRaises(ValueError):wheel_reader([root],{wheel.name:"0"*64})(wheel.name,"a/LICENSE")

    def test_store_portaudio_selection(self):
        self.assertNotIn(PA_KEEP,PA_REMOVE)
        self.assertEqual(len(PA_REMOVE),6)


if __name__=="__main__":unittest.main()
