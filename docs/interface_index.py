"""Run with python docs/interface_index.py from the checkout."""
import ast
from pathlib import Path

root = Path(__file__).resolve().parents[1]
lines = ["# 桌面端 Python 接口索引", "",
         "从源码静态生成。列出入口和各模块的顶层函数、类及直接定义的方法，包含内部实现。点击签名查看源码。内部方法和平台实现可能随版本变化。", "",
         "修改签名后运行 `python docs/interface_index.py`。网络协议见 [HTTP API](API.md)。", ""]
for path in [root / "app.py", *sorted((root / "desktop_app").glob("*.py"))]:
    if path.stem.endswith("_checks"):
        continue
    source = path.relative_to(root).as_posix()
    lines.extend([f"## {source}", ""])
    for node in ast.parse(path.read_text(encoding="utf-8-sig")).body:
        if isinstance(node, ast.ClassDef):
            lines.extend([f"### {node.name}", ""])
            members = node.body
        else:
            members = [node]
        for fn in members:
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                prefix = node.name + "." if isinstance(node, ast.ClassDef) else ""
                signature = f"{prefix}{fn.name}({ast.unparse(fn.args)})"
                lines.append(f"- [`{signature}`](../{source}#L{fn.lineno})")
        if isinstance(node, ast.ClassDef):
            lines.append("")
    lines.append("")
(root / "docs" / "INTERFACES.md").write_text("\n".join(lines).rstrip()+"\n", encoding="utf-8")
