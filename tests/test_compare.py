import unittest

from goosie_diff.compare import compare_tools

class TestCompareTools(unittest.TestCase):

    def test_added_removed_retained(self):
        previous = [
            {"name": "search_docs"},
            {"name": "get_article"},
        ]
        current = [
            {"name": "search_docs"},
            {"name": "list_articles"},
        ]

        expected = {
            "added": ["list_articles"],
            "removed": ["get_article"],
            "retained": ["search_docs"],
        }

        self.assertEqual(compare_tools(previous, current), expected)

    def test_identical_inventories(self):
        tools = [{"name": "search_docs"}]

        expected = {
            "added": [],
            "removed": [],
            "retained": ["search_docs"],
        }

        self.assertEqual(compare_tools(tools, tools), expected)

    def test_empty_inventories(self):
        expected = {
            "added": [],
            "removed": [],
            "retained": [],
        }

        self.assertEqual(compare_tools([], []), expected)

    def test_duplicate_names(self):
        tools = [
            {"name": "search_docs"},
            {"name": "search_docs"},
        ]

        with self.assertRaises(ValueError):
            compare_tools(tools, [])

    def test_missing_name(self):
        with self.assertRaises(ValueError):
            compare_tools([{}], [])

    def test_order_independence(self):
        previous = [{"name": "b"}, {"name": "a"}]
        current = [{"name": "a"}, {"name": "b"}]

        expected = {
            "added": [],
            "removed": [],
            "retained": ["a", "b"],
        }

        self.assertEqual(compare_tools(previous, current), expected)
