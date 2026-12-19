"""Tests for NetSonar portable mode and portable ZIP packaging contract."""

import importlib
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import autostart
import config
import store
import update

ROOT = Path(__file__).resolve().parents[1]
BUILD_PS1 = ROOT / "packaging" / "build.ps1"


class PortableDetectionTests(unittest.TestCase):
    def test_env_override_enables_portable_mode(self):
        with mock.patch.dict(os.environ, {"NETSONAR_PORTABLE": "1"}):
            self.assertTrue(config.is_portable())

    def test_frozen_marker_file_enables_portable_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / config.PORTABLE_MARKER
            marker.write_text("portable", encoding="ascii")
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("NETSONAR_PORTABLE", None)
                with mock.patch.object(config, "IS_FROZEN", True), \
                     mock.patch.object(config, "EXE_DIR", tmp):
                    self.assertTrue(config.is_portable())

    def test_frozen_without_marker_is_not_portable(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("NETSONAR_PORTABLE", None)
                with mock.patch.object(config, "IS_FROZEN", True), \
                     mock.patch.object(config, "EXE_DIR", tmp):
                    self.assertFalse(config.is_portable())

    def test_portable_user_data_dir_and_store_dir(self):
        with tempfile.TemporaryDirectory() as tmp:
            exe_path = str(Path(tmp) / "NetSonar.exe")
            (Path(tmp) / config.PORTABLE_MARKER).write_text("1", encoding="ascii")
            with mock.patch("sys.frozen", True, create=True), \
                 mock.patch("sys.executable", exe_path), \
                 mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("NETSONAR_PORTABLE", None)
                reloaded = importlib.reload(config)
                try:
                    self.assertTrue(reloaded.IS_PORTABLE)
                    self.assertEqual(
                        Path(reloaded.USER_DATA_DIR).resolve(),
                        (Path(tmp) / "data").resolve(),
                    )
                    self.assertEqual(
                        store.store_dir().resolve(),
                        (Path(tmp) / "data" / "store").resolve(),
                    )
                finally:
                    # Reload back to non-frozen dev defaults so other tests stay clean.
                    pass
            importlib.reload(config)


class PortableAutostartGuardTests(unittest.TestCase):
    def test_autostart_never_touches_registry_in_portable_mode(self):
        with mock.patch.object(config, "is_portable", return_value=True), \
             mock.patch.object(autostart, "_controller") as factory:
            self.assertFalse(autostart.is_autostart_enabled())
            self.assertFalse(autostart.enable_autostart())
            self.assertFalse(autostart.set_autostart(True))
            self.assertTrue(autostart.disable_autostart())
            self.assertTrue(autostart.set_autostart(False))
            self.assertFalse(autostart.retarget_launch(r"C:\Portable\NetSonar.exe"))
            factory.assert_not_called()


class PortableUpdateGuardTests(unittest.TestCase):
    def test_portable_asset_name_and_can_self_update(self):
        self.assertEqual(update.portable_asset_name("v0.7.0"), "NetSonar-0.7.0-portable.zip")
        with mock.patch.object(update, "is_installed", return_value=True), \
             mock.patch.object(config, "is_portable", return_value=True):
            self.assertTrue(update.is_portable())
            self.assertFalse(update.can_self_update())

    def test_installer_actions_blocked_in_portable_mode(self):
        with tempfile.TemporaryDirectory() as tmp:
            fake_exe = Path(tmp) / "NetSonar-0.7.0.exe"
            fake_exe.write_bytes(b"mz")
            with mock.patch.object(config, "is_portable", return_value=True):
                with self.assertRaises(update.UpdateError):
                    update.launch_installer(fake_exe)
                with self.assertRaises(update.UpdateError):
                    update.run_installer_elevated(fake_exe)
                with self.assertRaises(update.UpdateError):
                    update.spawn_install_baton(fake_exe, os.getpid(), "0.7.0")


class PortableBuildContractTests(unittest.TestCase):
    def test_build_script_produces_portable_zip_with_marker_and_hash(self):
        text = BUILD_PS1.read_text(encoding="utf-8")
        self.assertIn("[switch]$SkipPortable", text)
        self.assertIn("$VersionedStem-portable", text)
        self.assertIn("portable.flag", text)
        self.assertIn("PORTABLE-README.txt", text)
        self.assertIn("Compress-Archive", text)
        self.assertIn("$PortableZip.sha256", text)
        # Preserve installer contract: never enumerate $ReleaseDir inside build.ps1
        self.assertNotIn("Get-ChildItem -LiteralPath $ReleaseDir", text)


if __name__ == "__main__":
    unittest.main()
