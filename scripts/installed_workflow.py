"""Bounded installed-package GUI acceptance on the disposable Windows runner."""

from __future__ import annotations

import argparse
import csv
import ctypes as C
import ctypes.wintypes as W
import hashlib
import json
import math
import os
import re
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Callable


class Unverified(RuntimeError):
    """The automated interaction could not establish the requested evidence."""


class NumericalMismatch(ValueError):
    """The actual result differs from the independent numerical oracle."""


NUM = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"


def verify_linear(log: str) -> dict:
    matches = re.findall(r"\by\s*=\s*(" + NUM + r")\s*x\s*\+\s*(" + NUM + r")", log)
    if not matches:
        raise Unverified("No completed linear equation in the new application log")
    slope, intercept = map(float, matches[-1])
    if not all(math.isfinite(x) for x in (slope, intercept)) or abs(slope - 2) > 1e-5 or abs(intercept - 3) > 1e-5:
        raise NumericalMismatch(f"Expected y=2x+3; got slope={slope}, intercept={intercept}")
    return {"slope": slope, "intercept": intercept}


def verify_oscillator(path: Path) -> dict:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames not in (["x", "f"], ["x", "f0"], ["x", "f0", "f1"]):
            raise Unverified(f"Unexpected scalar solution columns: {reader.fieldnames}")
        rows = [(float(row["x"]), float(row[reader.fieldnames[1]])) for row in reader]
    if len(rows) != 1000 or not all(math.isfinite(x) and math.isfinite(y) for x, y in rows):
        raise NumericalMismatch("Expected 1000 finite solution samples")
    if abs(rows[0][0]) > 1e-8 or abs(rows[-1][0] - 20) > 1e-8 or any(a[0] >= b[0] for a, b in zip(rows, rows[1:])):
        raise NumericalMismatch("Unexpected oscillator domain")
    error = max(abs(y - math.cos(x)) for x, y in rows)
    if error > 0.002:
        raise NumericalMismatch(f"Oscillator maximum error {error:.8g} exceeds 0.002")
    return {"points": len(rows), "max_abs_error": error, "first_y": rows[0][1], "last_y": rows[-1][1]}


def riccati_exact(x: float) -> float:
    """Independent closed form for f'=1+0.5f-0.1f², f(0)=0."""
    delta = math.sqrt(65.0)
    upper, lower = (5 + delta) / 2, (5 - delta) / 2
    ratio = (upper / lower) * math.exp(-delta * x / 10)
    return (upper - ratio * lower) / (1 - ratio)


def verify_riccati(path: Path) -> dict:
    # The pinned pipeline appends the highest derivative to the solution for display/export.
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        headers = next(reader, None)
        if headers != ["x", "f0", "f1"]:
            raise Unverified(f"Unexpected Riccati solution/derivative columns: {headers}")
        rows = []
        for row in reader:
            if len(row) != 3:
                raise NumericalMismatch("Expected exactly three values per Riccati sample")
            try:
                rows.append(tuple(map(float, row)))
            except ValueError as exc:
                raise NumericalMismatch("Non-numeric Riccati sample") from exc
    if len(rows) != 1000 or not all(math.isfinite(v) for row in rows for v in row):
        raise NumericalMismatch("Expected 1000 finite Riccati solution/derivative samples")
    if abs(rows[0][0]) > 1e-8 or abs(rows[-1][0] - 5) > 1e-8 or any(a[0] >= b[0] for a, b in zip(rows, rows[1:])):
        raise NumericalMismatch("Unexpected Riccati domain")
    expected = [riccati_exact(x) for x, _, _ in rows]
    error = max(abs(y - exact) for (_, y, _), exact in zip(rows, expected))
    derivative_error = max(abs(dy - (1 + 0.5 * exact - 0.1 * exact**2))
                           for (_, _, dy), exact in zip(rows, expected))
    if error > 0.002 or derivative_error > 0.002:
        raise NumericalMismatch(f"Riccati errors: solution={error:.8g}, derivative={derivative_error:.8g}; limit 0.002")
    return {"equation": "Riccati Equation", "points": len(rows), "max_abs_error": error,
            "max_derivative_abs_error": derivative_error,
            "first_y": rows[0][1], "last_y": rows[-1][1]}


def retain_riccati_export(path: Path, output: Path) -> dict:
    """Keep the fresh synthetic CSV independently of the numerical oracle outcome."""
    raw = path.read_bytes()
    if len(raw) > 1024 * 1024:
        raise Unverified("Synthetic Riccati export exceeds the evidence size limit")
    import base64
    evidence = {"csv_base64": base64.b64encode(raw).decode("ascii"),
                "csv_sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
    (output / "riccati-export.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    return evidence


def footer_target(
    controls: list[dict], client: list[int], count: int, from_right: int,
    right_only: bool, scale: float = 1.0,
) -> dict:
    """Recognize the pinned Tk sibling button layout, rejecting ambiguity."""
    left, top, right, bottom = client
    groups: dict[int, list[dict]] = {}
    for control in controls:
        x1, y1, x2, y2 = control["rect"]
        if (not left <= x1 < x2 <= right or not top <= y1 < y2 <= bottom
                or not 45 * scale <= x2 - x1 <= 320 * scale
                or not 16 * scale <= y2 - y1 <= 80 * scale
                or not 0 <= bottom - y2 <= 45 * scale
                or (right_only and (x1 + x2) / 2 <= (left + right) / 2)):
            continue
        groups.setdefault(control["parent"], []).append(control)
    matches = []
    for group in groups.values():
        group.sort(key=lambda c: c["rect"][0])
        if len(group) != count or right - group[-1]["rect"][2] > 45 * scale:
            continue
        if not right_only and group[0]["rect"][0] - left > 45 * scale:
            continue
        if max(c["rect"][3] for c in group) - min(c["rect"][3] for c in group) > 20 * scale:
            continue
        if any(a["rect"][2] > b["rect"][0] for a, b in zip(group, group[1:])):
            continue
        matches.append(group[-from_right])
    if len(matches) != 1:
        raise Unverified("Could not uniquely identify the expected footer control group")
    return matches[0]


def equation_text_target(controls: list[dict], client: list[int], scale: float) -> dict:
    """The RegressionLab result has one centered Text widget above its middle frame."""
    left, top, right, bottom = client
    matches = []
    for control in controls:
        x1, y1, x2, y2 = control["rect"]
        if (left <= x1 < x2 <= right and top <= y1 < y2 <= bottom
                and 0 <= y1 - top <= 35 * scale and 20 * scale <= y2 - y1 <= 120 * scale
                and x2 - x1 >= 70 * scale and abs((x1 + x2 - left - right) / 2) <= 35 * scale):
            matches.append(control)
    if len(matches) != 1:
        raise Unverified("Could not uniquely identify the centered result equation Text widget")
    return matches[0]


def select_window(
    matches: list[tuple[int, str]], foreground: int | None
) -> tuple[int, str] | None:
    """Use a unique eligible window or the matching foreground window, never enumeration order."""
    if len(matches) == 1:
        return matches[0]
    active = [item for item in matches if item[0] == foreground]
    return active[0] if len(active) == 1 else None


def foreground_signature(windows: list[dict], titles: set[str]) -> tuple | None:
    """Only a unique, eligible matching foreground window may establish readiness."""
    matches = [w for w in windows if w["eligible"] and w["foreground"] and w["title"] in titles]
    if len(matches) != 1:
        return None
    w = matches[0]
    return (w["handle"], w["title"], w["owner"], w["root_owner"], tuple(w["rect"]))


class ForegroundStability:
    """Require consecutive identical observations; reset when the HWND or layout changes."""

    def __init__(self, required: int = 5):
        if required < 2:
            raise ValueError("At least two foreground observations are required")
        self.required = required
        self.signature: tuple | None = None
        self.count = 0

    def observe(self, signature: tuple | None) -> int | None:
        if signature is None:
            self.signature = None
            self.count = 0
            return None
        self.count = self.count + 1 if signature == self.signature else 1
        self.signature = signature
        return signature[0] if self.count >= self.required else None


def log_tails(roots: list[Path], app: str, limit: int = 8192) -> list[dict]:
    """Retain bounded diagnostic tails from the synthetic runner's known app paths."""
    filename = {"RegressionLab": "regressionlab.log", "DifferentialLab": "differential_lab.log"}[app]
    result = []
    for index, root in enumerate(roots):
        path = root / filename
        if path.is_file():
            try:
                with path.open("rb") as stream:
                    size = stream.seek(0, 2)
                    stream.seek(max(0, size - limit))
                    result.append({"root_index": index, "file": filename, "bytes": size,
                                   "tail": stream.read(limit).decode("utf-8", errors="replace")})
            except OSError as exc:
                result.append({"root_index": index, "file": filename, "error": str(exc)})
    return result


class Desktop:
    def __init__(self, pid: int):
        self.pid = pid
        self.u = C.WinDLL("user32", use_last_error=True)
        self.u.GetForegroundWindow.restype = W.HWND
        self.u.GetWindowThreadProcessId.argtypes = [W.HWND, C.POINTER(W.DWORD)]
        self.u.GetWindowThreadProcessId.restype = W.DWORD
        self.u.GetWindowTextW.argtypes = [W.HWND, W.LPWSTR, C.c_int]
        self.u.GetWindowRect.argtypes = [W.HWND, C.POINTER(W.RECT)]
        self.u.GetClientRect.argtypes = [W.HWND, C.POINTER(W.RECT)]
        self.u.ClientToScreen.argtypes = [W.HWND, C.POINTER(W.POINT)]
        self.u.GetParent.argtypes = [W.HWND]
        self.u.GetParent.restype = W.HWND
        self.u.GetDpiForWindow.argtypes = [W.HWND]
        self.u.GetDpiForWindow.restype = W.UINT
        self.u.WindowFromPoint.argtypes = [W.POINT]
        self.u.WindowFromPoint.restype = W.HWND
        self.u.SetCursorPos.argtypes = [C.c_int, C.c_int]
        self.u.mouse_event.argtypes = [W.DWORD, W.DWORD, W.DWORD, W.DWORD, W.WPARAM]
        self.u.GetClipboardSequenceNumber.restype = W.DWORD
        self.u.GetClipboardOwner.restype = W.HWND
        self.u.SetForegroundWindow.argtypes = [W.HWND]
        self.u.IsWindowVisible.argtypes = [W.HWND]
        self.u.IsWindowEnabled.argtypes = [W.HWND]
        self.u.IsIconic.argtypes = [W.HWND]
        self.u.GetWindow.argtypes = [W.HWND, W.UINT]
        self.u.GetWindow.restype = W.HWND
        self.u.GetAncestor.argtypes = [W.HWND, W.UINT]
        self.u.GetAncestor.restype = W.HWND
        self.u.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, C.c_int]
        self.u.SendMessageTimeoutW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM,
                                               W.UINT, W.UINT, C.POINTER(C.c_size_t)]
        self.u.SendMessageTimeoutW.restype = W.LPARAM
        self.u.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
        self.u.keybd_event.argtypes = [W.BYTE, W.BYTE, W.DWORD, W.WPARAM]
        self.callback = C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
        self.u.EnumWindows.argtypes = [self.callback, W.LPARAM]
        self.u.EnumChildWindows.argtypes = [W.HWND, self.callback, W.LPARAM]
        self.steps: list[str] = []
        self.selections: list[dict] = []
        self.control_actions: list[dict] = []

    def title(self, hwnd: int) -> str:
        value = C.create_unicode_buffer(2048)
        self.u.GetWindowTextW(hwnd, value, len(value))
        return value.value

    def windows(self) -> list[tuple[int, str]]:
        result = []
        @self.callback
        def visit(hwnd, _):
            owner = W.DWORD()
            self.u.GetWindowThreadProcessId(hwnd, C.byref(owner))
            if owner.value == self.pid and self.u.IsWindowVisible(hwnd):
                result.append((hwnd, self.title(hwnd)))
            return True
        self.u.EnumWindows(visit, 0)
        return result

    def window_details(self) -> list[dict]:
        """Describe visible windows of the installed process for bounded diagnostics."""
        foreground = self.u.GetForegroundWindow()
        details = []
        for hwnd, title in self.windows():
            name = C.create_unicode_buffer(256)
            self.u.GetClassNameW(hwnd, name, len(name))
            rect = W.RECT()
            has_rect = bool(self.u.GetWindowRect(hwnd, C.byref(rect)))
            enabled = bool(self.u.IsWindowEnabled(hwnd))
            minimized = bool(self.u.IsIconic(hwnd))
            details.append({
                "handle": hwnd,
                "title": title,
                "class": name.value,
                "owner": self.u.GetWindow(hwnd, 4),  # GW_OWNER
                "root_owner": self.u.GetAncestor(hwnd, 3),  # GA_ROOTOWNER
                "foreground": hwnd == foreground,
                "enabled": enabled,
                "minimized": minimized,
                "rect": [rect.left, rect.top, rect.right, rect.bottom] if has_rect else None,
                "eligible": enabled and not minimized and has_rect
                and rect.right > rect.left and rect.bottom > rect.top,
            })
        return details

    def wait_matching(
        self, predicate: Callable[[str], bool], description: str, seconds: int = 35
    ) -> int:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            details = self.window_details()
            matches = [(w["handle"], w["title"]) for w in details
                       if w["eligible"] and predicate(w["title"])]
            foreground = next((w["handle"] for w in details if w["foreground"]), None)
            selected = select_window(matches, foreground)
            if selected is not None:
                self.steps.append(selected[1])
                self.selections.append({
                    "expected": description,
                    "selected": selected[0],
                    "reason": "unique-eligible" if len(matches) == 1 else "matching-foreground",
                    "windows": details,
                })
                return selected[0]
            time.sleep(0.25)
        self.selections.append({"expected": description, "selected": None,
                                "windows": self.window_details()})
        raise Unverified(f"Could not identify an eligible window for {description}")

    def wait(self, titles: set[str], seconds: int = 35) -> int:
        return self.wait_matching(lambda title: title in titles, str(sorted(titles)), seconds)

    def wait_stable_foreground(self, titles: set[str], seconds: int = 35) -> int:
        """Do not activate a transient Tk wrapper; let the expected modal finish opening."""
        deadline = time.monotonic() + seconds
        tracker = ForegroundStability()
        transitions = []
        details = []
        while time.monotonic() < deadline:
            details = self.window_details()
            signature = foreground_signature(details, titles)
            if signature is not None and self.u.GetForegroundWindow() != signature[0]:
                signature = None
            if not transitions or signature != tracker.signature:
                transitions.append({"elapsed": round(seconds - (deadline - time.monotonic()), 3),
                                    "signature": signature})
            selected = tracker.observe(signature)
            if selected is not None:
                self.steps.append(signature[1])
                self.selections.append({"expected": str(sorted(titles)), "selected": selected,
                                        "reason": "stable-matching-foreground",
                                        "consecutive_observations": tracker.count,
                                        "transitions": transitions, "windows": details})
                return selected
            time.sleep(0.25)
        self.selections.append({"expected": str(sorted(titles)), "selected": None,
                                "reason": "stable-foreground-timeout",
                                "transitions": transitions, "windows": details})
        raise Unverified(f"No stable foreground window for {sorted(titles)}")

    def activate(self, hwnd: int) -> None:
        if self.u.GetForegroundWindow() != hwnd:
            self.u.SetForegroundWindow(hwnd)
            time.sleep(0.25)
        if self.u.GetForegroundWindow() != hwnd or hwnd not in {h for h, _ in self.windows()}:
            raise Unverified("Could not establish foreground of the expected application window")

    def key(self, hwnd: int, vk: int, modifier: int = 0) -> None:
        self.activate(hwnd)
        if modifier:
            self.u.keybd_event(modifier, 0, 0, 0)
        try:
            self.u.keybd_event(vk, 0, 0, 0)
            self.u.keybd_event(vk, 0, 2, 0)
        finally:
            if modifier:
                self.u.keybd_event(modifier, 0, 2, 0)
        time.sleep(0.3)

    def text(self, hwnd: int, value: str) -> None:
        # Unicode input avoids dependence on the Windows keyboard layout.
        self.activate(hwnd)
        class Keyboard(C.Structure):
            _fields_ = [("vk", W.WORD), ("scan", W.WORD), ("flags", W.DWORD), ("time", W.DWORD), ("extra", W.WPARAM)]
        class Mouse(C.Structure):
            _fields_ = [("x", W.LONG), ("y", W.LONG), ("data", W.DWORD), ("flags", W.DWORD), ("time", W.DWORD), ("extra", W.WPARAM)]
        class InputUnion(C.Union):
            _fields_ = [("key", Keyboard), ("mouse", Mouse)]
        class Input(C.Structure):
            _anonymous_ = ("data",)
            _fields_ = [("kind", W.DWORD), ("data", InputUnion)]
        raw = value.encode("utf-16-le")
        units = [int.from_bytes(raw[i:i + 2], "little") for i in range(0, len(raw), 2)]
        events = (Input * (2 * len(units)))()
        for i, unit in enumerate(units):
            events[2*i].kind = events[2*i+1].kind = 1
            events[2*i].key = Keyboard(0, unit, 4, 0, 0)
            events[2*i+1].key = Keyboard(0, unit, 6, 0, 0)
        self.u.SendInput.argtypes = [W.UINT, C.POINTER(Input), C.c_int]
        self.u.SendInput.restype = W.UINT
        if self.u.SendInput(len(events), events, C.sizeof(Input)) != len(events):
            raise Unverified("Unicode keyboard injection was not accepted")
        time.sleep(0.4)

    def controls(self, hwnd: int) -> tuple[list[dict], list[int], float]:
        self.activate(hwnd)
        rect = W.RECT()
        origin = W.POINT()
        if not self.u.GetClientRect(hwnd, C.byref(rect)) or not self.u.ClientToScreen(hwnd, C.byref(origin)):
            raise Unverified("Could not establish the client area of the expected window")
        client = [origin.x, origin.y, origin.x + rect.right, origin.y + rect.bottom]
        scale = (self.u.GetDpiForWindow(hwnd) or 96) / 96
        children = []

        @self.callback
        def visit(child, _):
            owner = W.DWORD()
            self.u.GetWindowThreadProcessId(child, C.byref(owner))
            name = C.create_unicode_buffer(256)
            self.u.GetClassNameW(child, name, len(name))
            box = W.RECT()
            if (owner.value == self.pid and self.u.IsWindowVisible(child)
                    and self.u.IsWindowEnabled(child) and name.value == "TkChild"
                    and not self.u.GetWindow(child, 5)  # GW_CHILD: exclude container windows
                    and self.u.GetWindowRect(child, C.byref(box))):
                children.append({"handle": child, "parent": self.u.GetParent(child),
                                 "rect": [box.left, box.top, box.right, box.bottom]})
            return True

        self.u.EnumChildWindows(hwnd, visit, 0)
        return children, client, scale

    def click_control(self, hwnd: int, control: dict) -> None:
        self.activate(hwnd)
        left, top, right, bottom = control["rect"]
        x, y = (left + right) // 2, (top + bottom) // 2
        hit = self.u.WindowFromPoint(W.POINT(x, y))
        if hit != control["handle"] or self.u.GetAncestor(hit, 2) != hwnd:
            raise Unverified("Pointer target does not match the identified control")
        if not self.u.SetCursorPos(x, y) or self.u.GetForegroundWindow() != hwnd:
            raise Unverified("Could not establish the pointer target")
        if self.u.WindowFromPoint(W.POINT(x, y)) != hit:
            raise Unverified("Control moved before the click")
        self.u.mouse_event(0x0002, 0, 0, 0, 0)
        self.u.mouse_event(0x0004, 0, 0, 0, 0)
        time.sleep(0.5)

    def footer(self, hwnd: int, label: str, count: int, from_right: int, right_only: bool) -> None:
        children, client, scale = self.controls(hwnd)
        event = {"action": label, "client": client, "scale": scale, "controls": children}
        self.control_actions.append(event)
        target = footer_target(children, client, count, from_right, right_only, scale)
        event["selected"] = target
        self.click_control(hwnd, target)

    def copy_equation(self, hwnd: int) -> str:
        children, client, scale = self.controls(hwnd)
        event = {"action": "copy result equation", "client": client, "controls": children}
        self.control_actions.append(event)
        target = equation_text_target(children, client, scale)
        event["selected"] = target
        self.click_control(hwnd, target)
        # Read-only Tk Text supports selection and copy. Require fresh clipboard ownership
        # by the installed app; never consume existing clipboard data from another process.
        sequence = self.u.GetClipboardSequenceNumber()
        self.key(hwnd, 0x24, 0x11)  # Ctrl+Home
        self.u.keybd_event(0x11, 0, 0, 0)
        try:
            self.key(hwnd, 0x23, 0x10)  # Ctrl+Shift+End
        finally:
            self.u.keybd_event(0x11, 0, 2, 0)
        self.key(hwnd, ord("C"), 0x11)
        owner = W.DWORD()
        self.u.GetWindowThreadProcessId(self.u.GetClipboardOwner(), C.byref(owner))
        if self.u.GetClipboardSequenceNumber() == sequence or owner.value != self.pid:
            raise Unverified("Could not establish a fresh equation copy from the installed process")
        text = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", "Get-Clipboard -Raw"],
                              capture_output=True, encoding="utf-8", check=True, timeout=10,
                              creationflags=0x08000000).stdout
        if self.u.GetClipboardOwner() is None or self.u.GetClipboardSequenceNumber() == sequence:
            raise Unverified("Equation clipboard evidence became unavailable")
        return text[:4096]

    def choose_no(self, hwnd: int) -> None:
        buttons = []
        @self.callback
        def visit(child, _):
            name = C.create_unicode_buffer(256)
            self.u.GetClassNameW(child, name, len(name))
            if name.value == "Button" and self.title(child).replace("&", "").casefold() in {"no", "nein"}:
                buttons.append(child)
            return True
        self.u.EnumChildWindows(hwnd, visit, 0)
        self.activate(hwnd)
        if len(buttons) != 1 or not self.u.PostMessageW(buttons[0], 0x00F5, 0, 0):
            raise Unverified("Native No button could not be selected uniquely")

    def file_dialog(self, hwnd: int, path: Path) -> None:
        self.key(hwnd, ord("N"), 0x12)  # Alt+N: standard English filename field
        self.key(hwnd, ord("A"), 0x11)
        self.text(hwnd, str(path))
        self.key(hwnd, 13)

    def failure_details(self, path: Path) -> dict:
        """Capture the actual foreground of this process only, without dismissing errors."""
        details = self.window_details()
        report = {"windows": details, "native_dialog_text": []}
        active = next((w for w in details if w["foreground"] and w["eligible"]), None)
        if active is None:
            return report
        hwnd = active["handle"]
        if active["class"] == "#32770":
            texts = report["native_dialog_text"]

            @self.callback
            def visit(child, _):
                if len(texts) >= 16:
                    return False
                name = C.create_unicode_buffer(256)
                self.u.GetClassNameW(child, name, len(name))
                owner = W.DWORD()
                self.u.GetWindowThreadProcessId(child, C.byref(owner))
                if owner.value == self.pid and name.value == "Static" and self.u.IsWindowVisible(child):
                    buffer = C.create_unicode_buffer(2048)
                    count = C.c_size_t()
                    if self.u.SendMessageTimeoutW(child, 0x000D, len(buffer), C.addressof(buffer),
                                                  2, 250, C.byref(count)) and buffer.value:
                        texts.append(buffer.value)
                return True

            self.u.EnumChildWindows(hwnd, visit, 0)
        if self.u.GetForegroundWindow() == hwnd:
            try:
                self.screenshot(hwnd, path)
                report["screenshot"] = path.name
            except Exception as exc:
                report["screenshot_error"] = str(exc)
        return report

    def screenshot(self, hwnd: int, path: Path) -> None:
        from PIL import ImageGrab
        self.activate(hwnd)
        rect = W.RECT()
        if not self.u.GetWindowRect(hwnd, C.byref(rect)):
            raise Unverified("Could not locate result window")
        ImageGrab.grab(bbox=(rect.left, rect.top, rect.right, rect.bottom)).save(path)


def observed_process(pid: int, install: Path) -> dict:
    """Record actual module paths and one process-specific TCP/UDP snapshot."""
    command = f'''$ErrorActionPreference='Stop'; $p=Get-Process -Id {pid};
    $mods=@(); $me=$null; $net=$null; $ne=$null;
    try {{ $mods=@($p.Modules | ForEach-Object {{ [ordered]@{{ name=$_.ModuleName; path=$_.FileName }} }}) }} catch {{ $me=$_.Exception.Message }};
    try {{ $net=[ordered]@{{ tcp=@(Get-NetTCPConnection -ErrorAction Stop | Where-Object OwningProcess -eq {pid} | ForEach-Object {{ [string]$_.State }}); udp_count=@(Get-NetUDPEndpoint -ErrorAction Stop | Where-Object OwningProcess -eq {pid}).Count }} }} catch {{ $ne=$_.Exception.Message }};
    [ordered]@{{ path=$p.Path; modules=$mods; module_error=$me; network=$net; network_error=$ne }} | ConvertTo-Json -Depth 6 -Compress'''
    try:
        output = subprocess.run(["pwsh", "-NoProfile", "-NonInteractive", "-Command", command], capture_output=True, text=True, timeout=30, check=True, creationflags=0x08000000)
        record = json.loads(output.stdout)
        record["from_installed_package"] = bool(record["path"]) and Path(record["path"]).resolve().is_relative_to(install.resolve())
        for item in record["modules"]:
            path = Path(item["path"])
            if path.resolve().is_relative_to(install.resolve()):
                item["package_relative_path"] = path.resolve().relative_to(install.resolve()).as_posix()
                if re.fullmatch(r"(?:msvcp140|vcruntime140|concrt140|vcomp140|vccorlib140)(?:_[a-z0-9_]+)?\.dll", item["name"], re.I):
                    item["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        return record
    except Exception as exc:
        return {"observation_error": str(exc)}


def regression(desktop: Desktop, app_roots: list[Path], temp: Path, output: Path, report: dict) -> None:
    fixture = temp / "linear.csv"
    fixture.write_text("x,ux,y,uy\n" + "".join(f"{x},0.1,{2*x+3},0.1\n" for x in range(1, 8)), encoding="ascii")
    equation = desktop.wait({"Tipo de ecuación", "Equation type", "Gleichungstyp"})
    desktop.key(equation, 13)
    loop = desktop.wait({"Ajuste normal", "Normal fitting", "Normale Anpassung"})
    desktop.choose_no(loop)
    upload = desktop.wait({"Subir archivo de datos", "Upload data file", "Datendatei hochladen"})
    desktop.file_dialog(upload, fixture)
    variables = desktop.wait({"Datos", "Data", "Daten"})
    name = "store_acceptance_linear"
    desktop.text(variables, name)
    desktop.key(variables, 13)
    result = desktop.wait({name}, seconds=60)
    desktop.screenshot(result, output / "RegressionLab-functional.png")
    copied = desktop.copy_equation(result)
    report["displayed_equation"] = copied
    report["numerics"] = verify_linear(copied)
    report["numerical_source"] = "copied installed result Text widget"

    def automatic_plots() -> list[Path]:
        return [
            p for root in app_roots for p in (root / "output").rglob("*")
            if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".pdf"}
        ]

    if automatic_plots():
        raise NumericalMismatch("Displaying a result created an automatic plot file")
    destination = temp / "explicit-plot.png"
    desktop.key(result, ord("S"), 0x11)
    save = desktop.wait({"Save", "Save As", "Guardar", "Guardar como", "Speichern", "Speichern unter"})
    desktop.file_dialog(save, destination)
    from PIL import Image
    deadline = time.monotonic() + 15
    while True:
        try:
            with Image.open(destination) as image:
                if image.format != "PNG":
                    raise NumericalMismatch("Explicit plot export did not produce PNG")
                image.load()
            break
        except (OSError, SyntaxError):
            if time.monotonic() >= deadline:
                raise Unverified("Explicit plot export did not create a readable PNG")
            time.sleep(0.25)
    report["plots"] = [{"name": destination.name, "sha256": hashlib.sha256(destination.read_bytes()).hexdigest(), "bytes": destination.stat().st_size}]
    report["plot_found"] = True
    report["plot_source"] = "explicit user-selected export"
    if automatic_plots():
        raise NumericalMismatch("Explicit export also created an automatic plot file")
    report["automatic_plot_files"] = []


def differential(desktop: Desktop, temp: Path, output: Path, report: dict) -> None:
    equation = desktop.wait({"Choose an Equation"})
    # The pinned catalog sorts categories, then keeps YAML order within a category.
    # A new ODE session selects Mathematics / Riccati first. Use the exact title
    # as a gate, and an independent Riccati oracle rather than the oscillator oracle.
    desktop.screenshot(equation, output / "DifferentialLab-equation.png")
    desktop.footer(equation, "Continue", count=2, from_right=1, right_only=False)
    config = desktop.wait({"Solve - Riccati Equation"})
    desktop.screenshot(config, output / "DifferentialLab-configuration.png")
    desktop.footer(config, "Solve", count=2, from_right=1, right_only=True)
    result_titles = {"Results — Riccati Equation"}
    result = desktop.wait_stable_foreground(result_titles, seconds=90)
    desktop.screenshot(result, output / "DifferentialLab-functional.png")
    # The HWND can change during modal initialization; reacquire after capture.
    result = desktop.wait_stable_foreground(result_titles)
    desktop.footer(result, "Export CSV", count=3, from_right=3, right_only=True)
    save = desktop.wait_stable_foreground({"Save As", "Guardar como", "Speichern unter"})
    destination = temp / "riccati.csv"
    try:
        desktop.file_dialog(save, destination)
        desktop.wait_stable_foreground({"Export saved"})
    finally:
        if destination.is_file():
            evidence = retain_riccati_export(destination, output)
            report["csv_sha256"] = evidence["csv_sha256"]
    if not destination.is_file():
        raise Unverified("CSV export did not create the requested file")
    report["numerics"] = verify_riccati(destination)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--app", choices=("RegressionLab", "DifferentialLab"), required=True)
    p.add_argument("--pid", type=int, required=True)
    p.add_argument("--install-location", type=Path, required=True)
    p.add_argument("--family", required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    report = {"app": a.app, "status": "not-verified", "observations": [], "limitations": "GUI navigation assumes the pinned Tk layout and English native file dialog accelerators. Controls are selected by validated visible sibling geometry, not accessibility names. Process TCP/UDP snapshots are not exhaustive network tracing or clean-device evidence."}
    desktop = None
    roots: list[Path] = []
    try:
        desktop = Desktop(a.pid)
        before = observed_process(a.pid, a.install_location)
        report["observations"].append(before)
        if not before.get("from_installed_package"):
            raise Unverified("Could not verify the process was started from the installed MSIX")
        local = Path(os.environ["LOCALAPPDATA"])
        roots = [local / a.app, local / "Packages" / a.family / "LocalCache" / "Local" / a.app]
        main_window = desktop.wait_matching(lambda title: title.startswith(a.app), a.app)
        desktop.key(main_window, 13)
        with tempfile.TemporaryDirectory(prefix="store-acceptance-") as temp:
            if a.app == "RegressionLab":
                regression(desktop, roots, Path(temp), a.output, report)
            else:
                differential(desktop, Path(temp), a.output, report)
        log_name = {"RegressionLab": "regressionlab.log", "DifferentialLab": "differential_lab.log"}[a.app]
        automatic_logs = [p for root in roots for p in root.glob(f"{log_name}*") if p.is_file()]
        report["automatic_log_files"] = [p.name for p in automatic_logs]
        if automatic_logs:
            raise NumericalMismatch("The installed application created a persistent log")
        report["status"] = "passed"
    except NumericalMismatch as exc:
        report.update(status="failed", reason=str(exc))
    except Exception as exc:
        report.update(status="not-verified", reason=str(exc))
    finally:
        report["observations"].append(observed_process(a.pid, a.install_location))
        if report["status"] != "passed":
            report["diagnostic_logs"] = log_tails(roots, a.app)
            if desktop is not None:
                try:
                    report["failure_details"] = desktop.failure_details(a.output / f"{a.app}-failure.png")
                except Exception as exc:
                    report["diagnostic_error"] = str(exc)
        if desktop is not None:
            report["steps"] = desktop.steps
            report["visible_titles"] = [t for _, t in desktop.windows()]
            report["window_selections"] = desktop.selections
            report["control_actions"] = desktop.control_actions
        (a.output / "installed-workflow.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Installed scientific workflow: {report['status']}: {report.get('reason', '')}")
    if report["status"] == "failed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
