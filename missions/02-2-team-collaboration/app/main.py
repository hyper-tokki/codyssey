"""협업 실습용 예시 프로그램: 할 일 관리 CLI.

팀원이 기능을 나눠 맡기 좋은 작은 뼈대입니다.
데이터는 JSON 파일에 저장합니다.

사용법:
    python3 app/main.py add "장보기"
    python3 app/main.py list
    python3 app/main.py done 1
    python3 app/main.py delete 1
"""

import argparse
import json
import sys
from pathlib import Path

DEFAULT_DATA_FILE = Path(__file__).with_name("todos.json")


class TodoStore:
    """JSON 파일에 할 일을 저장/조회하는 작은 저장소."""

    def __init__(self, data_file=DEFAULT_DATA_FILE):
        self.data_file = Path(data_file)
        self.todos = self._load()

    def _load(self):
        if not self.data_file.exists():
            return []
        try:
            data = json.loads(self.data_file.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
        return data if isinstance(data, list) else []

    def _save(self):
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        self.data_file.write_text(
            json.dumps(self.todos, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def add(self, title):
        title = title.strip()
        if not title:
            raise ValueError("할 일 제목은 비어 있을 수 없습니다.")
        next_id = max((todo["id"] for todo in self.todos), default=0) + 1
        todo = {"id": next_id, "title": title, "done": False}
        self.todos.append(todo)
        self._save()
        return todo

    def list(self):
        return list(self.todos)

    def complete(self, todo_id):
        todo = self._find(todo_id)
        todo["done"] = True
        self._save()
        return todo

    def delete(self, todo_id):
        todo = self._find(todo_id)
        self.todos.remove(todo)
        self._save()
        return todo

    def _find(self, todo_id):
        for todo in self.todos:
            if todo["id"] == todo_id:
                return todo
        raise KeyError(f"{todo_id}번 할 일이 없습니다.")


def format_todos(todos):
    if not todos:
        return "할 일이 없습니다."
    lines = []
    for todo in todos:
        mark = "x" if todo["done"] else " "
        lines.append(f"[{mark}] {todo['id']}. {todo['title']}")
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(description="할 일 관리 CLI")
    parser.add_argument("--data", default=str(DEFAULT_DATA_FILE),
                        help="데이터 JSON 파일 경로")
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="할 일 추가")
    p_add.add_argument("title", help="할 일 제목")

    sub.add_parser("list", help="할 일 목록")

    p_done = sub.add_parser("done", help="할 일 완료 처리")
    p_done.add_argument("id", type=int, help="완료할 할 일 번호")

    p_delete = sub.add_parser("delete", help="할 일 삭제")
    p_delete.add_argument("id", type=int, help="삭제할 할 일 번호")

    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    store = TodoStore(args.data)
    try:
        if args.command == "add":
            todo = store.add(args.title)
            print(f"추가했습니다: {todo['id']}. {todo['title']}")
        elif args.command == "list":
            print(format_todos(store.list()))
        elif args.command == "done":
            todo = store.complete(args.id)
            print(f"완료했습니다: {todo['id']}. {todo['title']}")
        elif args.command == "delete":
            todo = store.delete(args.id)
            print(f"삭제했습니다: {todo['id']}. {todo['title']}")
    except (ValueError, KeyError) as error:
        print(f"오류: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
