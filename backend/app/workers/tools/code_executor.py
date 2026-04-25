from __future__ import annotations

import ast
import json
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path
from typing import Any

from app.core.logging_config import get_logger

log = get_logger("flowai.tools.code_executor")

_TIMEOUT_SEC = 8


def run_python_code(code: str) -> str:
    """Run Python in a subprocess with a fresh interpreter (sandboxed by timeout + no network in code by default)."""
    wrapped = textwrap.dedent(code).strip()
    if not wrapped:
        return json.dumps({"ok": False, "error": "empty code"})
    try:
        parse_tree = ast.parse(wrapped, mode="exec")
    except SyntaxError as e:
        return json.dumps({"ok": False, "error": f"syntax: {e}"})

    disallowed: list[ast.AST] = [
        n
        for n in ast.walk(parse_tree)
        if isinstance(
            n,
            (
                ast.Import,
                ast.ImportFrom,
            ),
        )
    ]
    if disallowed:
        return json.dumps(
            {"ok": False, "error": "import statements are not allowed in the sandbox"},
        )

    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "script.py"
        p.write_text(wrapped, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, str(p)],
                capture_output=True,
                text=True,
                timeout=_TIMEOUT_SEC,
            )
        except subprocess.TimeoutExpired:
            return json.dumps({"ok": False, "error": "execution timed out"})
    return json.dumps(
        {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
        }
    )
