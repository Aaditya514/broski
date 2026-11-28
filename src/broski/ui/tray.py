"""Native Windows System Tray Icon and Quick Control Menu for broski."""

from __future__ import annotations

import logging

from PySide6.QtCore import QObject
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from broski.ui.signals import AssistantUIState, BroskiUISignals

logger = logging.getLogger("broski.ui.tray")


def create_tray_icon_pixmap(color_hex: str = "#58a6ff") -> QIcon:
    """Generate a clean, programmatic rounded status icon without external asset files."""
    pixmap = QPixmap(32, 32)
    pixmap.fill(QColor(0, 0, 0, 0))

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Outer circle ring
    painter.setBrush(QColor(color_hex))
    painter.setPen(QColor(255, 255, 255, 180))
    painter.drawEllipse(4, 4, 24, 24)

    # Inner core dot
    painter.setBrush(QColor(255, 255, 255, 240))
    painter.setPen(QColor(0, 0, 0, 0))
    painter.drawEllipse(11, 11, 10, 10)

    painter.end()
    return QIcon(pixmap)


class BroskiTrayIcon(QSystemTrayIcon):
    """System tray icon living quietly in the Windows notification area."""

    def __init__(self, signals: BroskiUISignals | None = None, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.signals = signals or BroskiUISignals()

        self._hud_visible = True
        self._dictation_active = False

        self.setIcon(create_tray_icon_pixmap("#58a6ff"))
        self.setToolTip("broski — Personal Windows AI Voice Assistant")

        self._setup_menu()
        self._connect_signals()

    def _setup_menu(self) -> None:
        """Construct context menu actions."""
        self.menu = QMenu()

        # Title header
        title_action = QAction("broski 🗣️", self.menu)
        title_action.setEnabled(False)
        self.menu.addAction(title_action)

        # Status text
        self.status_action = QAction("Status: Idle", self.menu)
        self.status_action.setEnabled(False)
        self.menu.addAction(self.status_action)

        self.menu.addSeparator()

        # Toggle HUD Visibility
        self.action_toggle_hud = QAction("Hide HUD Pill", self.menu)
        self.action_toggle_hud.triggered.connect(self._toggle_hud)
        self.menu.addAction(self.action_toggle_hud)

        # Toggle Continuous Dictation
        self.action_dictation = QAction("Continuous Dictation", self.menu)
        self.action_dictation.setCheckable(True)
        self.action_dictation.setChecked(False)
        self.action_dictation.triggered.connect(self._toggle_dictation)
        self.menu.addAction(self.action_dictation)

        self.menu.addSeparator()

        # Exit action
        self.action_exit = QAction("Exit broski", self.menu)
        self.action_exit.triggered.connect(self._on_exit)
        self.menu.addAction(self.action_exit)

        self.setContextMenu(self.menu)
        self.activated.connect(self._on_tray_activated)

    def _connect_signals(self) -> None:
        self.signals.state_changed.connect(self.update_state)
        self.signals.confirmation_requested.connect(self._on_confirmation_requested)
        self.signals.dictation_mode_toggled.connect(self._on_dictation_state_updated)

    def update_state(self, state_str: str) -> None:
        """Update tray status display and dynamic icon color."""
        try:
            state = AssistantUIState(state_str)
        except ValueError:
            state = AssistantUIState.IDLE

        state_colors = {
            AssistantUIState.IDLE: ("#58a6ff", "Status: Idle"),
            AssistantUIState.LISTENING: ("#3fb950", "Status: Listening..."),
            AssistantUIState.PROCESSING: ("#d29922", "Status: Thinking..."),
            AssistantUIState.SPEAKING: ("#bc8cff", "Status: Speaking..."),
            AssistantUIState.DICTATING: ("#f0883e", "Status: Dictating..."),
            AssistantUIState.CONFIRMING: ("#f85149", "Status: Action Needs Approval!"),
        }
        color, text = state_colors.get(state, ("#58a6ff", "Status: Idle"))
        self.setIcon(create_tray_icon_pixmap(color))
        self.status_action.setText(text)

    def _toggle_hud(self) -> None:
        self._hud_visible = not self._hud_visible
        self.action_toggle_hud.setText("Hide HUD Pill" if self._hud_visible else "Show HUD Pill")
        self.signals.hud_visibility_toggled.emit(self._hud_visible)

    def _toggle_dictation(self, checked: bool) -> None:
        self._dictation_active = checked
        self.signals.dictation_mode_toggled.emit(checked)

    def _on_dictation_state_updated(self, active: bool) -> None:
        self._dictation_active = active
        self.action_dictation.setChecked(active)

    def _on_confirmation_requested(self, request_id: str, tool_name: str, reason: str) -> None:
        """Display native Windows notification balloon for critical security operations."""
        self.showMessage(
            f"Security Confirmation: {tool_name}",
            f"Action requires approval: {reason}\nSay 'Confirm' or click in HUD.",
            QSystemTrayIcon.MessageIcon.Warning,
            6000,
        )

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._toggle_hud()

    def _on_exit(self) -> None:
        from PySide6.QtWidgets import QApplication

        app = QApplication.instance()
        if app:
            app.quit()
