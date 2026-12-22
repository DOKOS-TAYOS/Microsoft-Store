"""Portable synthetic graph/policy tests; no Windows DLL is loaded."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import system_provider_gate as s
from final_file_ledger import encode_ledger, ledger_digest


def encoded(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode()


def imp(name,*symbols,kind="normal"):
    return {"type":kind,"name":name,"symbols":list(symbols)}


def row(path,digit):
    return {"path":path,"bytes":1024,"sha256":digit*64,"machine":"x64"}


def graph(row, entries):
    return dict(row,imports=entries,linker_version=[14,52],certificate_directory_present=False,
                bound_directory_present=False,warnings=[])


class SystemProviderTests(unittest.TestCase):
    def setUp(self):
        exe=row("TransTools.exe","1")
        audio=row("_internal/_sounddevice_data/portaudio-binaries/libportaudio64bit.dll","2")
        tbb=row(s.TBB_CONSUMER,"3")
        crt=row("_internal/vcruntime140.dll","4")
        alias=dict(crt,path="_internal/nested/VCRUNTIME140.dll")
        files=[exe,audio,tbb,crt,alias]
        self.ledger=encode_ledger([{k:r[k] for k in ("path","bytes","sha256")} for r in files])
        self.inventory={"entry":"TransTools.exe","file_count":len(files),"pe_count":len(files),
                        "pe_architectures":{"x64":len(files)},"portaudio":audio,"files":files}
        tbb_fixture = [f"symbol{i}" for i in range(21)]
        fixture_pin=patch.object(s,"TBB_SYMBOLS_SHA",ledger_digest(("\n".join(sorted(tbb_fixture))+"\n").encode()))
        fixture_pin.start();self.addCleanup(fixture_pin.stop)
        self.graph=[graph(exe,[imp("kernel32.dll","LoadLibraryW"),imp("kernel32.dll","GetTickCount"),
                              imp("kernel32.dll","LoadLibraryW",kind="delay"),imp("comctl32.dll","#380"),
                              imp("vcruntime140.dll","memcpy")]),graph(audio,[imp("kernel32.dll","GetTickCount")]),
                    graph(tbb,[imp("tbb12.dll",*tbb_fixture)]),graph(crt,[]),graph(alias,[])]

    def inputs(self):
        i,g=encoded(self.inventory),encoded(self.graph)
        return self.ledger,ledger_digest(self.ledger),i,ledger_digest(i),g,ledger_digest(g)

    def project(self):return s.derive_requirements(*self.inputs())

    def policy(self,req):
        return {"schema":s.SCHEMA,**{k:req[k] for k in ("ledger_sha256","inventory_sha256","graph_sha256")},
                "target_host_version":[10,0,19041],"entries":[
                    {"dll":n,"disposition":d,"review_ref":"synthetic fixture only"} for n,d in (
                        ("kernel32.dll","probe-system32"),("comctl32.dll","activation-context-pending"),
                        ("tbb12.dll","optional-feature-pending"))]}

    def bind(self,req=None,policy=None):
        req=self.project() if req is None else req
        policy=self.policy(req) if policy is None else policy
        p=s.encode_policy(policy)
        return s.bind_policy(req,p,ledger_digest(p))

    def test_exact_join_and_normal_delay_consumers(self):
        result=self.project();self.assertEqual(len(result["external_pairs"]),24)
        self.assertEqual(len(result["packaged_basename_pairs"]),1)
        alias=result["packaged_basename_pairs"][0]
        self.assertEqual(len(alias["packaged_basename_paths"]),2)
        row=next(x for x in result["external_pairs"] if x["symbol"]=="LoadLibraryW")
        self.assertEqual(row["normal_consumers"],["TransTools.exe"]);self.assertEqual(row["delay_consumers"],["TransTools.exe"])
        row=next(x for x in result["external_pairs"] if x["symbol"]=="GetTickCount")
        self.assertEqual(len(row["normal_consumers"]),2)

    def test_policy_separates_pending_and_never_completes(self):
        bound=self.bind();self.assertEqual(len(bound["system32_pairs"]),2)
        self.assertEqual(len(bound["activation_context_pending"]),1)
        self.assertEqual(len(bound["optional_feature_pending"]),21)
        report=s.evaluate_checks(bound,lambda n,sym:{"loaded_module":n,"export_owner":"kernelbase.dll"})
        self.assertTrue(report["all_system32_pairs_resolved"]); self.assertFalse(report["external_scope_complete"])
        self.assertFalse(report["minimum_windows_validated"]); self.assertFalse(report["installed_acceptance"])
        self.assertFalse(report["dynamic_loads_validated"])

    def test_resolver_failures_and_invalid_owner(self):
        def fail(n,sym):
            if sym=="GetTickCount":raise ValueError("synthetic missing export")
            return {"loaded_module":n,"export_owner":"../foreign.dll"}
        r=s.evaluate_checks(self.bind(),fail)
        self.assertEqual(len(r["failures"]),2);self.assertFalse(r["all_system32_pairs_resolved"])

    def test_complete_graph_exact_identity(self):
        g=copy.deepcopy(self.graph);self.graph[0]["sha256"]="0"*64
        with self.assertRaises(ValueError):self.project()
        self.graph=g;self.graph.pop()
        with self.assertRaises(ValueError):self.project()
        self.graph.append(copy.deepcopy(self.graph[0]))
        with self.assertRaises(ValueError):self.project()

    def test_invalid_descriptors(self):
        for entry in (imp("../kernel32.dll","a"),imp("kernel32.dll","a","a"),imp("kernel32.dll","#0"),
                      imp("kernel32.dll","#65536"),imp("kernel32.dll","a b"),imp("kernel32.dll","a",kind="other")):
            with self.subTest(entry=entry):
                g=copy.deepcopy(self.graph);self.graph[0]["imports"].append(entry)
                with self.assertRaises(ValueError):self.project()
                self.graph=g
        self.graph[0]["warnings"]=["Import parse incomplete"]
        with self.assertRaises(ValueError):self.project()

    def test_duplicate_json_and_raw_pins(self):
        data=list(self.inputs());data[-1]="0"*64
        with self.assertRaises(ValueError):s.derive_requirements(*data)
        data=list(self.inputs());data[-2]=data[-2].replace(b'"machine":"x64"',b'"machine":"x64","machine":"x64"',1);data[-1]=ledger_digest(data[-2])
        with self.assertRaises(ValueError):s.derive_requirements(*data)

    def test_wrong_policy_pin_roster_or_candidate(self):
        r=self.project();p=self.policy(r);raw=s.encode_policy(p)
        with self.assertRaises(ValueError):s.bind_policy(r,raw,"0"*64)
        p["graph_sha256"]="0"*64
        with self.assertRaises(ValueError):self.bind(r,p)
        p=self.policy(r);p["entries"].pop()
        with self.assertRaises(ValueError):self.bind(r,p)
        p=self.policy(r);p["entries"].append(copy.deepcopy(p["entries"][0]))
        with self.assertRaises(ValueError):self.bind(r,p)

    def test_no_new_system_name_or_ordinals_without_review(self):
        self.graph[0]["imports"].append(imp("foreign.dll","export"));r=self.project();p=self.policy(r)
        p["entries"].append({"dll":"foreign.dll","disposition":"probe-system32","review_ref":"fixture"})
        with self.assertRaises(ValueError):self.bind(r,p)
        self.graph[0]["imports"].pop();self.graph[0]["imports"].append(imp("kernel32.dll","#1"))
        with self.assertRaises(ValueError):self.bind()

    def test_tbb_scope_drift_is_blocked(self):
        self.graph[0]["imports"].append(imp("tbb12.dll","symbol1"))
        with self.assertRaises(ValueError):self.bind()
        self.graph[0]["imports"].pop();self.graph[2]["imports"][0]["symbols"][0]="changed_symbol"
        with self.assertRaises(ValueError):self.bind()
        self.graph[2]["imports"][0]["symbols"].pop()
        with self.assertRaises(ValueError):self.bind()

    def test_no_inferred_host_or_placeholder_decision(self):
        r=self.project();p=self.policy(r);p["target_host_version"]=[10,0,17763]
        with self.assertRaises(ValueError):self.bind(r,p)
        p=self.policy(r);p["entries"][0]["review_ref"]="TODO"
        with self.assertRaises(ValueError):self.bind(r,p)
        p=self.policy(r);p["entries"][1]["disposition"]="probe-system32"
        with self.assertRaises(ValueError):self.bind(r,p)

    def test_windows_only_entry_refuses_non_windows(self):
        l,lh,i,ih,g,gh=self.inputs();r=self.project();p=s.encode_policy(self.policy(r))
        with patch.object(s.os,"name","posix"):
            with self.assertRaisesRegex(ValueError,"Windows probe unavailable"):
                s.run_windows_probe(frozen=Path("unused"),ledger_raw=l,ledger_sha=lh,inventory_raw=i,inventory_sha=ih,
                                    graph_raw=g,graph_sha=gh,policy_raw=p,policy_sha=ledger_digest(p))


if __name__=="__main__":unittest.main()
