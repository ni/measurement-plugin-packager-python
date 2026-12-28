"""Regression checks for measurement plug-in directory validation."""

import logging
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from ni_measurement_plugin_packager._support import _helpers


class PluginDirectoryTests(unittest.TestCase):
    """Check required files for single and batch builds."""

    def setUp(self) -> None:
        """Create an otherwise complete plug-in."""
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.plugin = self.root / "sample"
        self.plugin.mkdir()
        self.logger = logging.Logger(__name__)
        self.logger.addHandler(logging.NullHandler())
        for name in ("measurement.py", "start.bat", "pyproject.toml"):
            (self.plugin / name).touch()

    def test_missing_service_config(self) -> None:
        """Report the missing file before packaging."""
        with self.assertLogs(self.logger, level="ERROR") as logs:
            self.assertFalse(_helpers._is_valid_plugin_directory(self.plugin, self.logger))
        self.assertIn(".serviceconfig", " ".join(logs.output))

    def test_directory_is_not_a_service_config(self) -> None:
        """A directory with a matching name cannot replace a file."""
        (self.plugin / "Example.serviceconfig").mkdir()
        self.assertFalse(_helpers._is_valid_plugin_directory(self.plugin, self.logger))

    def test_nested_config_is_not_at_plugin_root(self) -> None:
        """Ignore files belonging to subdirectories such as .venv."""
        nested = self.plugin / ".venv"
        nested.mkdir()
        (nested / "Other.serviceconfig").touch()
        self.assertFalse(_helpers._is_valid_plugin_directory(self.plugin, self.logger))

    def test_named_service_config(self) -> None:
        """Allow a service name different from the directory name."""
        (self.plugin / "Example.serviceconfig").touch()
        self.assertTrue(_helpers._is_valid_plugin_directory(self.plugin, self.logger))

    def test_existing_requirements_still_apply(self) -> None:
        """A service configuration alone does not make a plug-in valid."""
        (self.plugin / "Example.serviceconfig").touch()
        for name in ("measurement.py", "start.bat", "pyproject.toml"):
            with self.subTest(name=name):
                path = self.plugin / name
                path.unlink()
                self.assertFalse(_helpers._is_valid_plugin_directory(self.plugin, self.logger))
                path.touch()

    def test_batch_discovery(self) -> None:
        """Only discover complete plug-ins."""
        other = self.root / "complete"
        other.mkdir()
        for name in ("measurement.py", "start.bat", "pyproject.toml", "Example.serviceconfig"):
            (other / name).touch()
        self.assertEqual(_helpers._get_valid_plugin_directories(self.root, self.logger), [other])
