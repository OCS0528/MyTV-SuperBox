import unittest
from scripts.update import parse_m3u

class PlaylistTest(unittest.TestCase):
    def test_channel(self):
        self.assertEqual(list(parse_m3u("#EXTM3U\n#EXTINF:-1,Example\nhttps://example.org/live\n")), [("#EXTINF:-1,Example","https://example.org/live")])
    def test_invalid(self):
        with self.assertRaises(ValueError):
            list(parse_m3u("<html>"))
    def test_hls(self):
        with self.assertRaises(ValueError):
            list(parse_m3u("#EXTM3U\n#EXT-X-VERSION:3\n"))

if __name__ == "__main__":
    unittest.main()
