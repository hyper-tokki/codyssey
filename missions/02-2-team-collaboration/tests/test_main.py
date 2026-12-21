import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from main import TodoStore, format_todos, main  # noqa: E402


class TodoStoreTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.data_file = Path(self.tmp.name) / "todos.json"
        self.store = TodoStore(self.data_file)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_and_list(self):
        self.store.add("장보기")
        self.store.add("운동하기")
        todos = self.store.list()
        self.assertEqual([t["title"] for t in todos], ["장보기", "운동하기"])
        self.assertEqual([t["id"] for t in todos], [1, 2])
        self.assertFalse(todos[0]["done"])

    def test_add_rejects_empty_title(self):
        with self.assertRaises(ValueError):
            self.store.add("   ")

    def test_complete_and_persistence(self):
        todo = self.store.add("보고서 쓰기")
        self.store.complete(todo["id"])
        reloaded = TodoStore(self.data_file)
        self.assertTrue(reloaded.list()[0]["done"])

    def test_delete(self):
        first = self.store.add("첫 번째")
        self.store.add("두 번째")
        self.store.delete(first["id"])
        self.assertEqual([t["title"] for t in self.store.list()], ["두 번째"])

    def test_missing_id_raises(self):
        with self.assertRaises(KeyError):
            self.store.complete(999)
        with self.assertRaises(KeyError):
            self.store.delete(999)

    def test_format_todos(self):
        self.assertEqual(format_todos([]), "할 일이 없습니다.")
        text = format_todos([{"id": 1, "title": "장보기", "done": True}])
        self.assertEqual(text, "[x] 1. 장보기")

    def test_cli_round_trip(self):
        data = str(self.data_file)
        self.assertEqual(main(["--data", data, "add", "CLI 테스트"]), 0)
        self.assertEqual(main(["--data", data, "list"]), 0)
        self.assertEqual(main(["--data", data, "done", "1"]), 0)
        self.assertEqual(main(["--data", data, "delete", "1"]), 0)
        self.assertEqual(main(["--data", data, "done", "1"]), 1)


if __name__ == "__main__":
    unittest.main()
