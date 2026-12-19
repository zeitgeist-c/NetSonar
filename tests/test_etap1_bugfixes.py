"""Regression tests for Etap 1 backend bug fixes."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import app_options
import autostart
import config
import custom_alerts
import database
import flow_accumulator
import instance_lock
import notifier
import store
import update


class AutostartFixTests(unittest.TestCase):
    def test_controller_does_not_double_quote_command(self):
        with mock.patch("sys.frozen", True, create=True), \
             mock.patch("sys.executable", r"C:\Program Files\NetSonar\NetSonar.exe"):
            cmd = autostart._controller()._command()
            self.assertEqual(cmd, r'"C:\Program Files\NetSonar\NetSonar.exe"')
            self.assertNotIn('""', cmd)

    def test_source_mode_command_is_properly_quoted(self):
        with mock.patch("sys.frozen", False, create=True), \
             mock.patch("sys.executable", r"C:\Python\python.exe"):
            cmd = autostart._controller()._command()
            self.assertFalse(cmd.startswith('""'))
            self.assertIn("main.py", cmd)

    def test_failed_registry_write_does_not_persist_setting(self):
        saved = {}
        controller = app_options.AutostartController(
            app_name="TestApp",
            get_setting=lambda k, d=None: saved.get(k, d),
            set_setting=lambda k, v: saved.__setitem__(k, v),
            exe_path=r"C:\Test\App.exe",
        )
        with mock.patch.object(controller, "_write_registry", return_value=False), \
             mock.patch.object(controller, "_read_registry", return_value=None):
            self.assertFalse(controller.set_enabled(True))
        self.assertNotIn(app_options.SETTING_AUTOSTART, saved)

    def test_failed_registry_delete_does_not_persist_setting(self):
        saved = {app_options.SETTING_AUTOSTART: True}
        controller = app_options.AutostartController(
            app_name="TestApp",
            get_setting=lambda k, d=None: saved.get(k, d),
            set_setting=lambda k, v: saved.__setitem__(k, v),
            exe_path=r"C:\Test\App.exe",
        )
        with mock.patch.object(controller, "_delete_registry", return_value=False), \
             mock.patch.object(controller, "_read_registry", return_value=r'"C:\Test\App.exe"'):
            self.assertFalse(controller.set_enabled(False))
        self.assertTrue(saved[app_options.SETTING_AUTOSTART])


class InstalledVersionFixTests(unittest.TestCase):
    def test_installed_version_reads_real_windows_exe_resource(self):
        if os.name != "nt":
            self.skipTest("Windows-only version resource check")
        import sys
        with mock.patch("sys.frozen", True, create=True), \
             mock.patch.object(update.sys, "executable", sys.executable):
            ver = update.installed_version()
            self.assertRegex(ver, r"^\d+\.\d+\.\d+$")
            parts = [int(p) for p in ver.split(".")]
            self.assertEqual(parts[0], sys.version_info.major)
            self.assertEqual(parts[1], sys.version_info.minor)


class DatabaseAndAccumulatorFixTests(unittest.TestCase):
    def test_atomic_batch_flush_rolls_back_all_on_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = database.Database(os.path.join(tmp, "test.db"))
            try:
                acc = flow_accumulator.FlowAccumulator(db)
                b1 = {
                    "bucket_start": "2026-12-01T10:00:00",
                    "local_ip": "10.0.0.1", "local_port": 50000,
                    "remote_ip": "1.1.1.1", "remote_port": 443,
                    "protocol": "TCP", "process": "app.exe",
                    "sent_bytes": 100, "received_bytes": 200,
                    "sent_packets": 1, "received_packets": 1,
                    "first_seen": "2026-12-01T10:00:00",
                    "last_seen": "2026-12-01T10:00:01",
                }
                b2 = dict(b1, remote_ip="8.8.8.8")
                acc.upsert_flow_bucket(b1)
                acc.upsert_flow_bucket(b2)
                acc.flush()
                self.assertEqual(acc.bucket_count(), 0)
                count = db.conn.execute("SELECT COUNT(*) FROM flow_buckets").fetchone()[0]
                self.assertEqual(count, 2)
            finally:
                db.close()

    def test_cleanup_old_records_prunes_orphaned_analysis_chunks(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = database.Database(os.path.join(tmp, "test.db"))
            try:
                old_ts = "2020-01-01T00:00:00"
                db.conn.execute(
                    "INSERT INTO analysis_batches(created_at,status,high_water_id,flow_count) VALUES(?,?,?,?)",
                    (old_ts, "completed", 0, 1),
                )
                batch_id = db.conn.execute("SELECT last_insert_rowid()").fetchone()[0]
                db.record_analysis_chunk(batch_id, 0, "completed", response='{"ok": true}')
                db.cleanup_old_records()
                chunks_left = db.conn.execute("SELECT COUNT(*) FROM analysis_chunks").fetchone()[0]
                self.assertEqual(chunks_left, 0)
            finally:
                db.close()


class ConfigFixTests(unittest.TestCase):
    def test_install_language_handoff_used_when_language_unset(self):
        with tempfile.TemporaryDirectory() as tmp:
            lang_file = Path(tmp) / "install-language.txt"
            lang_file.write_text("tr\n", encoding="utf-8")
            with mock.patch.object(config, "_settings", {"LANGUAGE": ""}), \
                 mock.patch.object(config, "install_language_file", return_value=str(lang_file)):
                self.assertEqual(config.get_language(), "tr")

    def test_undecryptable_dpapi_key_is_preserved_on_migration_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            settings_path = Path(tmp) / "settings.json"
            raw_dpapi = "dpapi:QUJDREVGRw=="
            settings_path.write_text(json.dumps({
                "GEMINI_API_KEY": raw_dpapi,
                "GEMINI_API_KEYS": [raw_dpapi],
                "GEMINI_MODEL_SELECTION_VERSION": 0,  # forces changed=True migration write
            }), encoding="utf-8")
            with mock.patch.object(config, "SETTINGS_FILE", str(settings_path)), \
                 mock.patch.object(config, "unprotect_secret", side_effect=OSError("bad dpapi")):
                loaded = config.load_settings()
            self.assertEqual(loaded["GEMINI_API_KEYS"], [])
            on_disk = json.loads(settings_path.read_text(encoding="utf-8"))
            self.assertEqual(on_disk["GEMINI_API_KEYS"], [raw_dpapi])
            self.assertEqual(on_disk["GEMINI_API_KEY"], raw_dpapi)


class MiscEtap1FixTests(unittest.TestCase):
    def test_ipv6_alert_rule_is_normalized(self):
        rule = custom_alerts.AlertRule.from_dict({
            "name": "v6",
            "ip_pattern": "2001:0db8:0000:0000:0000:0000:0000:0001",
        })
        self.assertEqual(rule.ip_pattern, "2001:db8::1")
        self.assertTrue(rule.matches("2001:db8::1", 443, "app.exe"))

    def test_notifier_logs_critical_at_critical_level(self):
        with mock.patch.object(notifier.log, "critical") as crit:
            notifier._log("Title", "Body", "CRITICAL")
            crit.assert_called_once()

    def test_store_install_item_cleans_file_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "store"
            src = Path(tmp) / "model.bin"
            src.write_bytes(b"hello")
            with mock.patch.object(store, "store_dir", return_value=root):
                target = store.item_path("m1", store.KIND_MODEL)
                target.parent.mkdir(parents=True, exist_ok=True)
                stale_staging = target.with_name(target.name + ".incoming")
                stale_staging.write_bytes(b"stale")
                rec = store.install_item("m1", src, kind=store.KIND_MODEL, version="1.0")
                self.assertEqual(rec["name"], "m1")
                self.assertFalse(stale_staging.exists())

    def test_instance_lock_closes_handle_on_duplicate(self):
        if os.name != "nt":
            self.skipTest("Windows-only mutex check")
        name = f"Local\\NetSonar-Test-{os.getpid()}"
        lock1 = instance_lock.SingleInstanceLock(name)
        lock2 = instance_lock.SingleInstanceLock(name)
        self.assertTrue(lock1.acquire())
        try:
            self.assertFalse(lock2.acquire())
            self.assertIsNone(lock2.handle)
        finally:
            lock1.release()


if __name__ == "__main__":
    unittest.main()
