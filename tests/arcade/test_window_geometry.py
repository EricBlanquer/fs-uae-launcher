"""FS-UAE Arcade's window opens where it was closed and shows a 16:9 picture.
Run from the repository's root with:

python3 -m unittest discover -s tests/arcade -v
"""

import os
import tempfile
import unittest
from types import SimpleNamespace
from unittest import mock

from arcade.ui import geometry
from arcade.ui.event import Event
from fsui.qt import QEvent, QMainWindow, Qt, init_qt


class PictureAreaTestCase(unittest.TestCase):
    def test_the_picture_is_16_9_and_centered(self):
        for size, area in (
            ((960, 540), (0, 0, 960, 540)),
            ((960, 840), (0, 150, 960, 540)),
            ((1920, 540), (480, 0, 960, 540)),
            ((1920, 1200), (0, 60, 1920, 1080)),
        ):
            self.assertEqual(area, geometry.picture_area(*size))

    def test_the_mouse_position_is_relative_to_the_picture(self):
        area = geometry.picture_area(960, 840)
        for position, expected in (
            ((0, 150), (0, 1080)),
            ((480, 420), (960, 540)),
            ((960, 690), (1920, 0)),
        ):
            point = SimpleNamespace(
                x=lambda x=position[0]: x, y=lambda y=position[1]: y
            )
            event = mock.Mock(
                **{
                    "type.return_value": QEvent.Type.MouseMove,
                    "position.return_value": point,
                    "pos.return_value": point,
                }
            )
            self.assertEqual(
                expected, Event.create_mouse_event(event, area)["pos"]
            )


class WindowGeometryTestCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = os.path.join(temp.name, geometry.WINDOW_FILE_NAME)
        self.settings = {}
        for target, name, value in (
            (geometry, "get_path", lambda: self.path),
            (geometry.settings, "get", lambda key: self.settings.get(key, "")),
        ):
            patch = mock.patch.object(target, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        init_qt()

    def save(self, state=Qt.WindowState.WindowNoState):
        window = QMainWindow()
        window.setGeometry(40, 50, 640, 360)
        window.setWindowState(state)
        geometry.save(window)

    def test_the_window_opens_where_it_was_closed(self):
        self.save()
        window = QMainWindow()
        self.assertTrue(geometry.restore(window))
        rect = window.geometry()
        self.assertEqual(
            (40, 50, 640, 360),
            (rect.x(), rect.y(), rect.width(), rect.height()),
        )

    def test_only_full_screen_is_not_restored(self):
        for state, expected in (
            (Qt.WindowState.WindowMaximized, True),
            (Qt.WindowState.WindowFullScreen, False),
        ):
            self.save(state)
            window = QMainWindow()
            self.assertTrue(geometry.restore(window))
            self.assertEqual(expected, window.isMaximized())
            self.assertFalse(window.isFullScreen())

    def test_nothing_to_restore(self):
        self.assertFalse(geometry.restore(QMainWindow()))
        with open(self.path, "wb") as f:
            f.write(b"damaged")
        self.assertFalse(geometry.restore(QMainWindow()))

    def test_turned_off(self):
        self.save()
        self.settings[geometry.REMEMBER_WINDOW_SETTING] = "0"
        self.assertFalse(geometry.restore(QMainWindow()))
        os.remove(self.path)
        self.save()
        self.assertFalse(os.path.exists(self.path))


if __name__ == "__main__":
    unittest.main()
