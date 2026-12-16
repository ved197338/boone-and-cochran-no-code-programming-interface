#!/usr/bin/env python3
"""
Boone and Cochran — Command-Line Interface (boone-cochran)
Provides CLI access to launch the app, list all supported boards, scan USB hardware,
query local or external AI models, and compile/upload firmware.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from backend.boards import BOARDS
from backend.board_detector import BoardDetector
from backend.compiler import BuildManager
from backend.external_ai import stream_external_chat
from backend.qwen_engine import QwenEngine


def cmd_boards() -> None:
    print("Supported Microcontroller Boards:")
    for bid, b in BOARDS.items():
        print(f"  {bid:<18} {b.name} — {b.chip}")


def cmd_status() -> None:
    hw = BoardDetector().scan_once()
    print("Hardware Detection:")
    print(f"  Connected : {hw.get('connected')}")
    print(f"  Board     : {hw.get('board_name')}")
    print(f"  Port      : {hw.get('port')}")
    print(f"  Details   : {hw.get('details')}")


def cmd_ask(args: argparse.Namespace) -> None:
    messages = [{"role": "user", "content": args.prompt}]
    if args.api_key or args.api_url or args.model:
        cfg = {
            "format": args.api_format,
            "base_url": args.api_url or "",
            "api_key": args.api_key or os.environ.get("BOONE_API_KEY", ""),
            "model": args.model or "gpt-4o-mini",
        }
        for tok in stream_external_chat(messages, cfg, board_id=args.board, build_mode=args.build):
            print(tok, end="", flush=True)
        print()
        return

    engine = QwenEngine.get_instance()
    if not engine.load_model():
        print("Local GGUF model not found. Provide --api-url/--api-key/--model or install a GGUF model.", file=sys.stderr)
        sys.exit(1)
    for tok in engine.stream_chat(messages, board_id=args.board, build_mode=args.build):
        print(tok, end="", flush=True)
    print()


def cmd_build(args: argparse.Namespace) -> None:
    code = Path(args.file).read_text(encoding="utf-8")
    bm = BuildManager()
    bid = args.board.lower()
    if bid in ("stm32", "stm32_l476rg"):
        ok, msg, _, raw = bm.build_stm32(code)
    elif bid in ("esp32", "esp32_devkit", "esp32_devkit_v1"):
        ok, msg, raw = bm.build_esp32(code)
    else:
        ok, msg, raw = bm.build_universal_board(bid, code)
    print(msg)
    if not ok and raw:
        print(raw, file=sys.stderr)
        sys.exit(1)


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="boone-cochran",
        description="Boone and Cochran — No-Code Programming Interface CLI",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("launch", help="Launch the desktop interface")
    sub.add_parser("boards", help="List all supported boards")
    sub.add_parser("status", help="Scan USB ports for connected boards")

    ask_p = sub.add_parser("ask", help="Generate firmware or explanations from CLI")
    ask_p.add_argument("prompt", help="Plain-English hardware prompt")
    ask_p.add_argument("--board", default="stm32_l476rg", help="Target board ID (see 'boards')")
    ask_p.add_argument("--build", action="store_true", help="Synthesize full firmware output")
    ask_p.add_argument("--api-format", default="openai", choices=["openai", "anthropic", "gemini"])
    ask_p.add_argument("--api-url", default="", help="External API base URL")
    ask_p.add_argument("--api-key", default="", help="External API key (or BOONE_API_KEY env)")
    ask_p.add_argument("--model", default="", help="External model name")

    bld_p = sub.add_parser("build", help="Compile firmware source file for a target board")
    bld_p.add_argument("--board", required=True, help="Target board ID")
    bld_p.add_argument("--file", required=True, help="Path to C/C++ firmware file")

    args = parser.parse_args()
    if args.command in (None, "launch"):
        from app import main as app_main
        app_main()
    elif args.command == "boards":
        cmd_boards()
    elif args.command == "status":
        cmd_status()
    elif args.command == "ask":
        cmd_ask(args)
    elif args.command == "build":
        cmd_build(args)


if __name__ == "__main__":
    main()

