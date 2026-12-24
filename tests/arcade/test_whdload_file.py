"""WHDLoad itself is taken from the scanned files when it is there. Run from the
repository's root with:

python3 -m unittest discover -s tests/arcade -v
"""

import io
import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from fsgs.amiga import launchhandler, whdload
from fsgs.amiga.launchhandler import LaunchHandler


class WHDLoadFileTestCase(unittest.TestCase):
    def install(self, found):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        files = mock.Mock()
        files.find_by_sha1.return_value = found
        files.open.return_value = io.BytesIO(b"WHDLoad")
        handler = LaunchHandler(SimpleNamespace(file=files), "Game", {}, None)
        ((sha1, name),) = whdload.binaries["19.2"].items()
        with mock.patch.object(launchhandler, "Downloader") as downloader:
            handler.install_whdload_file(sha1, temp.name, name)
        return os.path.join(temp.name, name), downloader.install_file_by_sha1

    def test_a_scanned_file_is_copied(self):
        path, download = self.install("/WHDLoad_19.2.zip#/C/WHDLoad")
        with open(path, "rb") as f:
            self.assertEqual(b"WHDLoad", f.read())
        download.assert_not_called()

    def test_another_file_is_downloaded(self):
        path, download = self.install(None)
        self.assertFalse(os.path.exists(path))
        download.assert_called_once()


if __name__ == "__main__":
    unittest.main()
