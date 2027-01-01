"""Automated test suite for Agent_GUI (SafetyGuard, Hands, TerminalTool, Eyes, FileQueueBridge)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent_gui.bridge import FileQueueBridge
from agent_gui.eyes import Eyes
from agent_gui.hands import Hands
from agent_gui.safety import SafetyGuard
from agent_gui.terminal import TerminalTool


def _make_cfg(tmp_dir: Path, dry_run: bool = True) -> dict:
    return {
        "safety": {
            "dry_run": dry_run,
            "pyautogui_failsafe": True,
            "kill_switch_hotkey": "f12",
            "action_pause_sec": 0.0,
            "log_file": str(tmp_dir / "logs" / "actions.jsonl"),
        },
        "eyes": {
            "capture_dir": str(tmp_dir / "captures"),
            "default_monitor": 1,
            "max_ui_elements": 80,
            "ocr_enabled": True,
        },
        "bridge": {
            "queue_dir": str(tmp_dir / "queue"),
            "poll_interval_sec": 0.05,
        },
    }


class TestSafetyGuard(unittest.TestCase):
    def test_dry_run_and_kill_switch_and_logging(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            safety = SafetyGuard(_make_cfg(Path(td), dry_run=True))

            allowed, status = safety.check_allowed("click", {"x": 10, "y": 20})
            self.assertFalse(allowed)
            self.assertEqual(status, "dry_run")

            safety.set_dry_run(False)
            allowed, status = safety.check_allowed("click", {"x": 10, "y": 20})
            self.assertTrue(allowed)
            self.assertEqual(status, "execute")

            safety.trigger_kill(reason="unit_test")
            allowed, status = safety.check_allowed("click", {"x": 10, "y": 20})
            self.assertFalse(allowed)
            self.assertEqual(status, "blocked_killed")

            safety.reset_kill()
            allowed, status = safety.check_allowed("click", {"x": 10, "y": 20})
            self.assertTrue(allowed)

            logs = safety.read_logs(limit=20)
            self.assertGreaterEqual(len(logs), 5)


class TestHands(unittest.TestCase):
    def test_dry_run_blocks_execution(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            hands = Hands(SafetyGuard(_make_cfg(Path(td), dry_run=True)))
            res = hands.move_mouse(500, 400, duration=0.1)
            self.assertFalse(res["executed"])
            self.assertEqual(res["status"], "dry_run")

            res_click = hands.click(x=500, y=400, button="left", clicks=1)
            self.assertFalse(res_click["executed"])
            self.assertEqual(res_click["status"], "dry_run")


class TestTerminalTool(unittest.TestCase):
    def test_dry_run_and_validation(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            term = TerminalTool(SafetyGuard(_make_cfg(Path(td), dry_run=True)))
            self.assertEqual(term.run_command("Write-Output HI")["status"], "dry_run")
            self.assertEqual(term.run_command("", shell="powershell")["status"], "error")
            self.assertEqual(term.run_command("echo hi", shell="invalid_sh")["status"], "error")
            self.assertEqual(term.run_command("echo hi", cwd=str(Path(td) / "missing"))["status"], "error")

    def test_live_powershell_and_cmd_and_timeout(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            term = TerminalTool(SafetyGuard(_make_cfg(Path(td), dry_run=False)))
            r_ps = term.run_command("Write-Output TEST_PS_OK", shell="powershell", timeout=15)
            self.assertTrue(r_ps["executed"])
            self.assertEqual(r_ps["status"], "ok")
            self.assertIn("TEST_PS_OK", r_ps["stdout"])

            r_cmd = term.run_command("echo TEST_CMD_OK", shell="cmd", timeout=15)
            self.assertTrue(r_cmd["executed"])
            self.assertEqual(r_cmd["status"], "ok")
            self.assertIn("TEST_CMD_OK", r_cmd["stdout"])

            r_to = term.run_command("Start-Sleep -Seconds 5", shell="powershell", timeout=1)
            self.assertTrue(r_to["timed_out"])
            self.assertEqual(r_to["status"], "timeout")


class TestEyesFindText(unittest.TestCase):
    def test_find_text_prefers_exact_word_over_line(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            eyes = Eyes(_make_cfg(Path(td), dry_run=True))
            fake_ocr = {
                "ok": True,
                "engine": "windows_ocr",
                "text": "Click Save Now\nSave",
                "lines": [
                    {"text": "Click Save Now", "left": 100, "top": 50, "width": 140, "height": 20, "center_x": 170, "center_y": 60},
                    {"text": "Save", "left": 300, "top": 200, "width": 50, "height": 20, "center_x": 325, "center_y": 210},
                ],
                "words": [
                    {"text": "Click", "left": 100, "top": 50, "width": 40, "height": 20, "center_x": 120, "center_y": 60},
                    {"text": "Save", "left": 145, "top": 50, "width": 40, "height": 20, "center_x": 165, "center_y": 60},
                    {"text": "Now", "left": 190, "top": 50, "width": 40, "height": 20, "center_x": 210, "center_y": 60},
                    {"text": "Save", "left": 300, "top": 200, "width": 50, "height": 20, "center_x": 325, "center_y": 210},
                ],
                "image_path": "fake.png",
            }
            with patch.object(eyes, "read_text_ocr", return_value=fake_ocr):
                res = eyes.find_text("save", image_path="fake.png")
                self.assertTrue(res["ok"])
                self.assertGreaterEqual(res["count"], 2)
                self.assertEqual(res["matches"][0]["kind"], "word")
                self.assertTrue(res["matches"][0]["exact"])

                phrase = eyes.find_text("Click Save", image_path="fake.png")
                self.assertEqual(phrase["count"], 1)
                self.assertEqual(phrase["matches"][0]["kind"], "line")


class TestFileQueueBridge(unittest.TestCase):
    def test_inbox_to_outbox_health_and_unknown_action(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg = _make_cfg(Path(td), dry_run=True)
            safety = SafetyGuard(cfg)
            eyes = Eyes(cfg)
            hands = Hands(safety)
            terminal = TerminalTool(safety)
            bridge = FileQueueBridge(cfg, safety, eyes, hands, terminal)

            req_ok = bridge.inbox_dir / "t1.json"
            req_ok.write_text(json.dumps({"id": "t1", "action": "health", "params": {}}), encoding="utf-8")
            out_ok = bridge.process_one(req_ok)
            data_ok = json.loads(out_ok.read_text(encoding="utf-8"))
            self.assertTrue(data_ok["ok"])
            self.assertEqual(data_ok["id"], "t1")
            self.assertFalse(req_ok.exists())

            req_bad = bridge.inbox_dir / "t2.json"
            req_bad.write_text(json.dumps({"id": "t2", "action": "does.not.exist"}), encoding="utf-8")
            out_bad = bridge.process_one(req_bad)
            data_bad = json.loads(out_bad.read_text(encoding="utf-8"))
            self.assertFalse(data_bad["ok"])
            self.assertIn("Unknown action", data_bad["error"])


if __name__ == "__main__":
    unittest.main()
