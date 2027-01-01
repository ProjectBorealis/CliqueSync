import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from pbpy import pbunreal


class GenerateProjectFilesTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.project = root / "Demo.uproject"
        self.source = root / "Source"
        self.selector = root / "UnrealVersionSelector.exe"
        self.selector.touch()
        self.mock("get_uproject_folder", root)
        self.mock("get_uproject_path", self.project)
        self.lookup = self.mock("get_unreal_version_selector_path", (self.selector, False))
        runner = patch.object(pbunreal.pbtools, "run")
        self.run_selector = runner.start()
        self.addCleanup(runner.stop)

    def mock(self, name, result):
        patcher = patch.object(pbunreal, name, return_value=result)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def test_no_source_directory_skips_descriptor_and_selector(self):
        pbunreal.generate_project_files()
        self.lookup.assert_not_called()
        self.run_selector.assert_not_called()

    def test_source_directory_alone_is_not_enough(self):
        self.source.mkdir()
        for data in ({"Plugins": [{"Name": "Demo"}]}, {"Modules": []}):
            with self.subTest(data=data):
                self.project.write_text(json.dumps(data), encoding="utf-8")
                pbunreal.generate_project_files()
                self.lookup.assert_not_called()
                self.run_selector.assert_not_called()

    def test_native_project_with_bom_generates_files(self):
        self.source.mkdir()
        data = {"Modules": [{"Name": "Demo", "Type": "Runtime"}]}
        self.project.write_text(json.dumps(data), encoding="utf-8-sig")
        pbunreal.generate_project_files()
        self.lookup.assert_called_once_with()
        self.run_selector.assert_called_once_with(
            [str(self.selector), "/projectfiles", str(self.project)]
        )
