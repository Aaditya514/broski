"""Unit tests for BroskiApplication coordinator and event dispatch."""

from __future__ import annotations

import os
from unittest.mock import AsyncMock, MagicMock

import pytest

os.environ["QT_QPA_PLATFORM"] = "offscreen"

try:
    from PySide6.QtWidgets import QApplication

    from broski.ui.app import BroskiApplication
    from broski.ui.signals import AssistantUIState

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
def test_broski_app_setup_ui(qapp: QApplication) -> None:
    app = BroskiApplication()
    app.setup_ui()

    assert app.hud is not None
    assert app.tray is not None
    assert app.hud.isVisible()


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_broski_app_sensory_dispatch(qapp: QApplication) -> None:
    app = BroskiApplication()

    state_calls: list[str] = []
    app.signals.state_changed.connect(state_calls.append)

    app._on_wake_word(0.85)
    assert AssistantUIState.LISTENING.value in state_calls

    app._on_speech_end()
    assert AssistantUIState.PROCESSING.value in state_calls

    app._on_barge_in()
    assert state_calls[-1] == AssistantUIState.LISTENING.value


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_broski_app_dictation_mode_toggle(qapp: QApplication) -> None:
    app = BroskiApplication()

    state_calls: list[str] = []
    app.signals.state_changed.connect(state_calls.append)

    app._set_dictation_mode(True)
    assert app.dictation_mode is True
    assert AssistantUIState.DICTATING.value in state_calls

    app._set_dictation_mode(False)
    assert app.dictation_mode is False
    assert AssistantUIState.IDLE.value in state_calls


@pytest.mark.skipif(not HAS_QT, reason="PySide6 required")
def test_broski_app_gui_confirmation(qapp: QApplication) -> None:
    app = BroskiApplication()
    mock_registry = MagicMock()
    mock_registry.execute = AsyncMock()
    app.tool_registry = mock_registry

    app._on_gui_confirmation("req_test_123", True)
    mock_registry.confirmation_manager.confirm.assert_called_once_with("req_test_123", approved=True)
