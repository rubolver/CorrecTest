"""Entry point for the CorrecTest desktop application."""
import json
import sys
import traceback
from pathlib import Path


def main():
    if "--autoprueba" in sys.argv:
        position = sys.argv.index("--autoprueba")
        target = Path(sys.argv[position + 1]) if position + 1 < len(sys.argv) else None
        try:
            from correctest.selftest import run
            result = run()
            status = {"ok": True, "resultado": result}
        except Exception:
            result = None
            status = {"ok": False, "error": traceback.format_exc()}
        if target is not None:
            target.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
        raise SystemExit(0 if status["ok"] else 1)
    from correctest.gui import main as start_gui
    start_gui()


if __name__ == "__main__":
    main()
