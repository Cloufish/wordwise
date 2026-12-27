import ast
from pathlib import Path

SOURCES = Path(__file__).resolve().parent.parent / "wordwise"
MESSAGES = {"askUser", "showInfo", "showWarning", "tooltip"}


def test_every_message_names_its_window():
    """Without a parent, Anki attaches a message to the active window. Right after a fetch
    that can be the progress window, which is about to be deleted: Anki then crashes."""
    calls = [
        (f"{path.name}:{node.lineno}", {keyword.arg for keyword in node.keywords})
        for path in SOURCES.glob("*.py")
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") in MESSAGES
    ]
    assert calls
    assert [place for place, arguments in calls if "parent" not in arguments] == []
