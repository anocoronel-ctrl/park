import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from parkquito.data import PARKINGS
from parkquito.driver import MapPanel


class ParkingMapTests(unittest.TestCase):
    def test_map_refits_markers_after_layout_size_changes(self):
        panel = MapPanel()
        panel.markers = []
        panel.add_marker = Mock()
        panel.remove_marker = Mock()
        panel.center_on = Mock()
        panel.size = (100, 285)
        marker = lambda **_: SimpleNamespace(bind=Mock(), color=None)

        with patch("parkquito.driver.MapMarker", side_effect=marker):
            panel.set_parkings(PARKINGS, Mock())
            initial_zoom = panel.zoom
            panel.size = (800, 285)

        self.assertEqual(panel.add_marker.call_count, len(PARKINGS))
        self.assertGreater(panel.zoom, initial_zoom)
        self.assertGreaterEqual(panel.zoom, 8)
        self.assertLessEqual(panel.zoom, 15)


if __name__ == "__main__":
    unittest.main()
