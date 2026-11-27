import hashlib
import tempfile
import unittest
from pathlib import Path
from main import manifest


class ManifestTests(unittest.TestCase):
    def test_digest_order_and_exclusions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "b.txt").write_bytes(b"hello")
            (root / "a.txt").write_bytes(b"")
            (root / ".git").mkdir()
            (root / ".git" / "config").write_text("ignored")
            (root / "linked").symlink_to(root / "b.txt")
            result = manifest(root)
            self.assertEqual([r['path'] for r in result], ['a.txt', 'b.txt'])
            self.assertEqual(result[1]['sha256'], hashlib.sha256(b'hello').hexdigest())
            self.assertEqual(result, manifest(root))

    def test_missing_root(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                manifest(Path(directory) / 'missing')
