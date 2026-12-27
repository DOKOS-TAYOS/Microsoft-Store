"""Portable shared HACL notice projection checks; no packaging."""
from argparse import ArgumentParser
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from assemble_tne import HACL_NOTICE_ROW, SUPPLEMENT, extra_material
from assemble_tt_retained import common_args, from_args
from derive_tne import sha


class HaclNoticeTests(TestCase):
    def test_exact_opt_in_and_historical_projection(self) -> None:
        hub = Path(__file__).resolve().parents[2]
        before = extra_material(hub)
        after = extra_material(hub, include_hacl=True)
        path, size, digest = HACL_NOTICE_ROW
        name = f"{SUPPLEMENT}/{path}"
        self.assertNotIn(name, before)
        self.assertEqual(set(after) - set(before), {name})
        self.assertEqual({k: after[k] for k in before}, before)
        self.assertEqual(len(after[name]), size)
        self.assertEqual(sha(after[name]), digest)

    def test_tt_cli_passes_only_explicit_opt_in(self) -> None:
        parser = ArgumentParser()
        common_args(parser)
        flags = [
            "--hub", "hub", "--baseline-inventory", "base",
            "--native-plan", "native", "--assembly-plan", "assembly",
            "--prior-report", "prior", "--extra-report", "extra",
            "--native-plan-sha256", "a" * 64,
            "--assembly-plan-sha256", "b" * 64,
        ]
        for option in ([], ["--include-hacl-notice"]):
            with patch("assemble_tt_retained.project") as project:
                from_args(parser.parse_args(flags + option))
                self.assertEqual(project.call_args.kwargs["include_hacl"], bool(option))
