from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from integration.validate_all import source_provenance


class SourceProvenanceTests(unittest.TestCase):
    def test_fingerprint_tracks_content_and_relative_names(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "module.py"
            source.write_text("value = 1\n", encoding="utf-8")
            first = source_provenance(root)["python_source_sha256"]
            self.assertEqual(first, source_provenance(root)["python_source_sha256"])
            source.write_text("value = 2\n", encoding="utf-8")
            second = source_provenance(root)["python_source_sha256"]
            self.assertNotEqual(first, second)
            source.rename(root / "renamed.py")
            self.assertNotEqual(second, source_provenance(root)["python_source_sha256"])

    def test_ignores_cache_and_non_python_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "module.py").write_text("value = 1\n", encoding="utf-8")
            first = source_provenance(root)["python_source_sha256"]
            cache = root / "__pycache__"
            cache.mkdir()
            (cache / "generated.py").write_text("ignored = True\n", encoding="utf-8")
            (root / "notes.md").write_text("Notes", encoding="utf-8")
            self.assertEqual(first, source_provenance(root)["python_source_sha256"])


if __name__ == "__main__":
    unittest.main()
