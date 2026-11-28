"""Unit tests for PySide6 Floating HUD pill widget."""

from __future__ import annotations

import os

import pytest

# Ensure Qt runs offscreen in headless test runners
os.environ["QT_QPA_PLATFORM"] = "offscreen"

try:
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QApplication

    from broski.ui.hud import FloatingHUDWidget
    from broski.ui.signals import AssistantUIState, BroskiUISignals

    HAS_QT = True
except ImportError:
    HAS_QT = False


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    """Ensure a singleton offscreen QApplication exists for widget testing."""
    if not HAS_QT:
        pytest.skip("PySide6 not installed")
    app = QApplication.instance()
    if app is None:
        app = QApplication(["-platform", "offscreen"])
    return app


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_hud_window_flags(qapp: QApplication) -> None:
    """Verify HUD possesses frameless, stay-on-top, and non-focus-stealing flags."""
    signals = BroskiUISignals()
    hud = FloatingHUDWidget(signals=signals)

    flags = hud.windowFlags()
    assert flags & Qt.WindowType.FramelessWindowHint
    assert flags & Qt.WindowType.WindowStaysOnTopHint
    assert flags & Qt.WindowType.Tool
    assert flags & Qt.WindowType.WindowDoesNotAcceptFocus


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_hud_state_transitions(qapp: QApplication) -> None:
    """Verify HUD visual text and indicator change with assistant state."""
    signals = BroskiUISignals()
    hud = FloatingHUDWidget(signals=signals)

    # 1. Idle
    signals.state_changed.emit(AssistantUIState.IDLE.value)
    assert "idle" in hud.status_label.text().lower()

    # 2. Listening
    signals.state_changed.emit(AssistantUIState.LISTENING.value)
    assert "listening" in hud.status_label.text().lower()

    # 3. Processing
    signals.state_changed.emit(AssistantUIState.PROCESSING.value)
    assert "thinking" in hud.status_label.text().lower()

    # 4. Speaking
    signals.state_changed.emit(AssistantUIState.SPEAKING.value)
    assert "speaking" in hud.status_label.text().lower()

    # 5. Dictating
    signals.state_changed.emit(AssistantUIState.DICTATING.value)
    assert "dictating" in hud.status_label.text().lower()


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_hud_audio_level_bar(qapp: QApplication) -> None:
    """Verify audio level bar tracks normalized mic input."""
    signals = BroskiUISignals()
    hud = FloatingHUDWidget(signals=signals)

    signals.audio_level_changed.emit(800.0, 0.45)
    assert hud.level_bar.value() == 45

    # Clamping tests
    signals.audio_level_changed.emit(2500.0, 1.5)
    assert hud.level_bar.value() == 100

    signals.audio_level_changed.emit(0.0, -0.2)
    assert hud.level_bar.value() == 0


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_hud_transcript_and_response_subtitles(qapp: QApplication) -> None:
    """Verify subtitle bubble shows transcripts and hides when empty."""
    signals = BroskiUISignals()
    hud = FloatingHUDWidget(signals=signals)
    hud.show()

    assert not hud.subtitle_label.isVisible()

    signals.transcript_received.emit("Open Obsidian notes")
    assert hud.subtitle_label.isVisible()
    assert "Open Obsidian notes" in hud.subtitle_label.text()

    signals.assistant_response.emit("Opened Obsidian, got you bro!")
    assert hud.subtitle_label.isVisible()
    assert "Opened Obsidian" in hud.subtitle_label.text()

    signals.transcript_received.emit("")
    assert not hud.subtitle_label.isVisible()


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_hud_confirmation_banner_lifecycle(qapp: QApplication) -> None:
    """Verify confirmation request banner displays and emits resolution signals."""
    signals = BroskiUISignals()
    hud = FloatingHUDWidget(signals=signals)
    hud.show()

    assert not hud.confirm_frame.isVisible()

    resolved_calls: list[tuple[str, bool]] = []
    signals.confirmation_resolved.connect(lambda req_id, app: resolved_calls.append((req_id, app)))

    # Request confirmation
    signals.confirmation_requested.emit("req999", "git_commit", "Commit requires user authorization.")
    assert hud.confirm_frame.isVisible()
    assert "git_commit" in hud.confirm_text.text()

    # Click approve button
    hud.btn_approve.click()
    assert len(resolved_calls) == 1
    assert resolved_calls[0] == ("req999", True)

    # Hide confirmation
    signals.confirmation_resolved.emit("req999", True)
    assert not hud.confirm_frame.isVisible()
