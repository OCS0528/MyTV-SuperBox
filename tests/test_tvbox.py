import unittest
from scripts.tvbox import warehouse
class WarehouseTest(unittest.TestCase):
    def test_approval(self):
        item = {"name":"Example","url":"https://example.org/config.json","format":"tvbox","enabled":True,"permission":"Example authorization"}
        self.assertEqual(len(warehouse([item,item])["urls"]),1)
        self.assertEqual(warehouse([{**item,"permission":""}]),{"urls":[]})
