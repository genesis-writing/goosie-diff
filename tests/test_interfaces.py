import copy
import unittest

from goosie_diff.compare import compare_interfaces


class TestInterfaces(unittest.TestCase):

    def setUp(self):
        self.previous = [{
            "name": "search_docs",
            "description": "Search documentation.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"}
                },
                "required": ["query"],
            },
        }]

        self.current = copy.deepcopy(self.previous)

    def test_identical_interfaces(self):
        result = compare_interfaces(
            self.previous, self.current
        )

        self.assertEqual(result["changes"], [])

    def test_description_change(self):
        self.current[0]["description"] = (
            "Search published documentation only."
        )

        result = compare_interfaces(
            self.previous, self.current
        )

        self.assertEqual(result["changes"], [{
            "tool": "search_docs",
            "change_type": "description_changed",
            "previous": "Search documentation.",
            "current": "Search published documentation only.",
        }])

    def test_description_removed(self):
        del self.current[0]["description"]

        result = compare_interfaces(
            self.previous, self.current
        )

        self.assertEqual(
            result["changes"][0]["current"], None
        )

        self.assertEqual(
            result["changes"][0]["change_type"],
            "description_changed",
        )

    def test_description_added(self):
        del self.previous[0]["description"]

        result = compare_interfaces(
            self.previous, self.current
        )

        self.assertEqual(
            result["changes"][0]["previous"], None
        )

        self.assertEqual(
            result["changes"][0]["change_type"],
            "description_changed",
        )

    def test_input_schema_change(self):
        schema = self.current[0]["inputSchema"]
        schema["properties"]["language"] = {
            "type": "string"
        }
        schema["required"].append("language")

        result = compare_interfaces(
            self.previous, self.current
        )

        self.assertEqual(result["changes"], [{
            "tool": "search_docs",
            "change_type": "input_schema_changed",
            "previous": self.previous[0]["inputSchema"],
            "current": self.current[0]["inputSchema"],
        }])

    def test_multiple_changes(self):
        self.current[0]["description"] = "New description."
        self.current[0]["inputSchema"] = {"type": "object"}

        result = compare_interfaces(
            self.previous, self.current
        )

        self.assertEqual(
            [change["change_type"]
             for change in result["changes"]],
            ["description_changed", "input_schema_changed"],
        )

        self.assertEqual(
            result["retained"], ["search_docs"]
        )

    def test_schema_key_order(self):
        self.current[0]["inputSchema"] = {
            "required": ["query"],
            "properties": {
                "query": {"type": "string"}
            },
            "type": "object",
        }

        result = compare_interfaces(
            self.previous, self.current
        )

        self.assertEqual(result["changes"], [])

    def test_unsupported_fields_ignored(self):
        self.current[0]["annotations"] = {
            "readOnlyHint": True
        }

        result = compare_interfaces(
            self.previous, self.current
        )

        self.assertEqual(result["changes"], [])

    def test_added_and_removed_tools(self):
        self.current[0]["name"] = "find_docs"

        result = compare_interfaces(
            self.previous, self.current
        )

        self.assertEqual(result["added"], ["find_docs"])
        self.assertEqual(result["removed"], ["search_docs"])
        self.assertEqual(result["changes"], [])
