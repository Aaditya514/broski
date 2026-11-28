"""Main desktop entry point for broski AI voice assistant.

Launches the unified full-duplex conversational voice assistant with PySide6
floating translucent HUD pill and system tray control menu.
"""

from __future__ import annotations

import argparse
import sys

from PySide6.QtWidgets import QApplication

from broski.config import get_settings
from broski.ui.app import BroskiApplication


def main() -> None:
    """Launch the broski desktop voice assistant."""
    parser = argparse.ArgumentParser(
        prog="broski",
        description="broski — Personal Windows AI Voice Assistant with PySide6 HUD & Tray",
    )
    parser.add_argument(
        "--headless",
        action="store_true",
        help="Run in terminal CLI mode without PySide6 graphical HUD or tray.",
    )
    parser.add_argument(
        "--dictation",
        action="store_true",
        help="Start directly in continuous dictation mode (injecting speech into active window).",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=None,
        help="Custom wake word sensitivity threshold (0.0 to 1.0).",
    )
    parser.add_argument(
        "--input-device",
        type=int,
        default=None,
        help="Input microphone audio device index (overrides automatic selection).",
    )
    parser.add_argument(
        "--output-device",
        type=int,
        default=None,
        help="Output speaker/earbud audio device index (overrides automatic selection).",
    )
    args = parser.parse_args()

    if args.headless:
        from broski.audio.cli import talk_main

        talk_main()
        return

    # Start PySide6 Desktop Application
    settings = get_settings()
    if args.threshold is not None:
        settings.audio.wake_word_threshold = args.threshold
    if args.input_device is not None:
        settings.audio.input_device_index = args.input_device
    if args.output_device is not None:
        settings.audio.output_device_index = args.output_device

    qapp = QApplication.instance()
    if qapp is None:
        qapp = QApplication(sys.argv)
    qapp.setQuitOnLastWindowClosed(False)  # Keep running in system tray

    broski_app = BroskiApplication(settings=settings)
    if args.dictation:
        broski_app.dictation_mode = True

    broski_app.setup_ui()
    broski_app.setup_voice_pipeline()
    broski_app.start()

    in_idx = settings.audio.input_device_index
    out_idx = settings.audio.output_device_index
    print("\n" + "=" * 65)
    print("  broski 🗣️ — Desktop AI Voice Assistant & Floating HUD")
    print("=" * 65)
    print(f"  🎤 Microphone:   [{in_idx}] (Active)")
    print(f"  🎧 Output:       [{out_idx}] (Active)")
    print("  🎯 Wake Words:   'Hey Broski', 'Broski', 'Hey Jarvis'")
    print("  💡 Quick Speak:  Say 'Hey Broski open Obsidian' all in one breath!")
    print("=" * 65)
    print("  ✓ Floating translucent HUD pill active at bottom of screen.")
    print("  ✓ System tray control icon active.\n")
    sys.stdout.flush()

    sys.exit(qapp.exec())


if __name__ == "__main__":
    main()
