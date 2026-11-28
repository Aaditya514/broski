"""Unit tests for PySide6 System Tray icon and control menu."""

from __future__ import annotations

import os

import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

try:
    from PySide6.QtWidgets import QApplication

    from broski.ui.signals import AssistantUIState, BroskiUISignals
    from broski.ui.tray import BroskiTrayIcon, create_tray_icon_pixmap

    HAS_QT = True
except ImportError:
    HAS_QT = False


@pytest.fixture(scope="session")
def qapp() -> QApplication:
    if not HAS_QT:
        pytest.skip("PySide6 required")
    app = QApplication.instance()
    if app is None:
        app = QApplication(["-platform", "offscreen"])
    return app


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_create_tray_icon_pixmap(qapp: QApplication) -> None:
    icon = create_tray_icon_pixmap("#3fb950")
    assert not icon.isNull()


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_tray_icon_menu_and_state(qapp: QApplication) -> None:
    signals = BroskiUISignals()
    tray = BroskiTrayIcon(signals=signals)

    assert tray.toolTip() == "broski — Personal Windows AI Voice Assistant"
    assert tray.contextMenu() is not None

    # Test state updates
    tray.update_state(AssistantUIState.LISTENING.value)
    assert "Listening" in tray.status_action.text()

    tray.update_state(AssistantUIState.SPEAKING.value)
    assert "Speaking" in tray.status_action.text()

    tray.update_state(AssistantUIState.CONFIRMING.value)
    assert "Approval" in tray.status_action.text()


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_tray_toggles(qapp: QApplication) -> None:
    signals = BroskiUISignals()
    tray = BroskiTrayIcon(signals=signals)

    hud_toggles: list[bool] = []
    signals.hud_visibility_toggled.connect(hud_toggles.append)

    tray._toggle_hud()
    assert len(hud_toggles) == 1
    assert hud_toggles[0] is False  # Was True, toggled to False

    dict_toggles: list[bool] = []
    signals.dictation_mode_toggled.connect(dict_toggles.append)

    tray._toggle_dictation(True)
    assert len(dict_toggles) == 1
    assert dict_toggles[0] is True
