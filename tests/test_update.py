import unittest
from scripts.update import parse_m3u, classify, playlist
from scripts.health import probe

class PlaylistTest(unittest.TestCase):
    def test_channel(self):
        self.assertEqual(list(parse_m3u("#EXTM3U\n#EXTINF:-1,Example\nhttps://example.org/live\n")), [("#EXTINF:-1,Example","https://example.org/live")])
    def test_categories(self):
        rows = {"https://192.0.2.1/live":'#EXTINF:-1 tvg-country="MY",Example'}
        self.assertEqual(classify(rows)["my"], rows)
        self.assertEqual(classify(rows)["ipv4"], rows)
        self.assertEqual(dict((url, info) for info, url in parse_m3u(playlist(rows))), rows)
    def test_unapproved_host(self):
        self.assertEqual(probe("https://example.org/live", set())["status"], "not_checked")
    def test_invalid(self):
        with self.assertRaises(ValueError):
            list(parse_m3u("<html>"))
    def test_hls(self):
        with self.assertRaises(ValueError):
            list(parse_m3u("#EXTM3U\n#EXT-X-VERSION:3\n"))

if __name__ == "__main__":
    unittest.main()
