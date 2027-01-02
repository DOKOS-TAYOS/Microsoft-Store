import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import prepare_tt_selected_inputs as prep
import collect_tt_selected_notices as notices

def digest(data):
    return hashlib.sha256(data).hexdigest()

class PrivatePreparationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.hub=self.root/"hub"
        self.retained=self.root/"retained"
        self.hub.mkdir(); self.retained.mkdir()

    def test_exact_zip_member_and_tamper(self):
        p=self.root/"receipt.zip"
        with zipfile.ZipFile(p,"x") as z:z.writestr("review.json",b"evidence")
        prep.check_zip(p,digest(p.read_bytes()))
        self.assertEqual(prep.get_member(p,"review.json",digest(b"evidence")),b"evidence")
        with self.assertRaisesRegex(ValueError,"Evidence member differs"):
            prep.get_member(p,"review.json",digest(b"different"))

    def test_duplicate_zip_member(self):
        p=self.root/"receipt.zip"
        with zipfile.ZipFile(p,"x") as z:
            z.writestr("review.json",b"evidence")
            with self.assertWarns(UserWarning):z.writestr("review.json",b"different")
        with self.assertRaisesRegex(ValueError,"Invalid evidence ZIP"):
            prep.check_zip(p,digest(p.read_bytes()))

    def test_notice_copy_and_separation(self):
        src=self.retained/"notice";src.write_bytes(b"notice\r\n")
        hdr=self.retained/"header";hdr.write_bytes(b"/* Copyright */\n")
        files=[{"root":"retained","source":x.name,"destination":dest,"bytes":len(x.read_bytes()),
                "sha256":digest(x.read_bytes()),"kind":kind} for x,dest,kind in [
            (src,"licenses/native-replacements/sndfile/LICENSE","notice"),(hdr,"header-evidence/sndfile/header.h","header")]]
        plan={"schema":"tt-step42-private-notice-inputs-v1","files":files}
        raw=json.dumps(plan).encode()
        q=self.hub/"plan.json";q.write_bytes(raw)
        output=self.root/"output"
        with patch.object(notices,"PLAN","plan.json"),patch.object(notices,"PLAN_SHA",digest(raw)):
            notices.collect(self.hub,self.retained,output)
            self.assertEqual((output/files[0]["destination"]).read_bytes(),src.read_bytes())
            self.assertEqual((output/files[1]["destination"]).read_bytes(),hdr.read_bytes())
            src.write_bytes(b"tamper")
            with self.assertRaisesRegex(ValueError,"Notice source differs"):
                notices.collect(self.hub,self.retained,self.root/"output-two")
            self.assertFalse((self.root/"output-two").exists())

if __name__=="__main__":unittest.main()
