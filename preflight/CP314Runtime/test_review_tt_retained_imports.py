"""Synthetic static resolution checks; no Windows DLL loading."""
import unittest
from review_tt_retained_imports import resolve, PROVIDERS, validate_import_report
from stage_tt_retained_native import BEFORE


class TestResolution(unittest.TestCase):
    def system(self,name,symbol):
        self.assertEqual(name,"kernel32.dll")
        return {"kind":"system","module":name,"symbol":symbol}

    def known(self,name):
        return name=="kernel32.dll"

    def test_exact_export_and_forwarder(self):
        providers={"python3.dll":{"PyX":"python314.PyX"},
                   "python314.dll":{"PyX":None}}
        result=resolve("python3.dll","PyX",providers,self.system,self.known)
        self.assertEqual(result["target"]["module"],"python314.dll")
        self.assertEqual(result["target"]["kind"],"packaged-export")
        self.assertEqual(resolve("kernel32.dll","Foo",providers,self.system,self.known)["kind"],"system")

    def test_no_fallback_missing_alias_unknown(self):
        def no_system(*args):self.fail("Unexpected fallback")
        for name,symbol in (("msvcp140.dll","missing"),("msvcp140-hash.dll","X"),("tbb12.dll","X")):
            with self.assertRaises(ValueError):
                resolve(name,symbol,{"msvcp140.dll":{"ok":None}},no_system,self.known)

    def test_forwarder_cycle(self):
        with self.assertRaises(ValueError):
            resolve("python3.dll","X",{"python3.dll":{"X":"python3.X"}},self.system,self.known)


    def test_require_exact_successful_import_report(self):
        plan={"replacement_inputs":{n:{"after":b} for n,b in BEFORE.items()}}
        native={p:{"path":p,"sha256":"9"*64,"bytes":1} for p in PROVIDERS.values()}
        report={"status":"PASS","native_plan_sha256":"a"*64,"failures":[],
                "providers":list(native.values()),"replacements":[
                 {"path":b["path"],"sha256":b["sha256"],"imports":[
                  {"kind":"normal","name":"kernel32.dll","symbols":["X"],"resolved":1}]}
                 for b in BEFORE.values()]}
        validate_import_report(report,plan,"a"*64,native)
        report["replacements"][0]["imports"][0]["resolved"]=0
        with self.assertRaises(ValueError):validate_import_report(report,plan,"a"*64,native)


if __name__=="__main__":
    unittest.main()
