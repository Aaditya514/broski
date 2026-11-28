"""Minimalist, translucent, non-focus-stealing floating HUD pill for broski.

Adheres strictly to the architectural requirement:
- Never steals keyboard/mouse focus from the active foreground window.
- Translucent dark glass styling with smooth state transitions.
- Interactive security confirmation banner for critical system tool operations.
"""

from __future__ import annotations

import logging

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from broski.ui.signals import AssistantUIState, BroskiUISignals

logger = logging.getLogger("broski.ui.hud")


class FloatingHUDWidget(QWidget):
    """Floating translucent desktop HUD pill displaying assistant state and live audio levels."""

    def __init__(self, signals: BroskiUISignals | None = None) -> None:
        super().__init__()
        self.signals = signals or BroskiUISignals()

        # Non-focus-stealing, always-on-top frameless tool window
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        self._drag_position: QPoint | None = None
        self._current_request_id: str | None = None
        self._current_state = AssistantUIState.IDLE

        self._setup_ui()
        self._connect_signals()

    def _setup_ui(self) -> None:
        """Construct the visual hierarchy of the HUD pill."""
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(10, 10, 10, 10)
        root_layout.setSpacing(6)

        # Main glass capsule container
        self.container = QFrame(self)
        self.container.setObjectName("hudContainer")
        self.container.setStyleSheet(
            """
            #hudContainer {
                background-color: rgba(18, 24, 32, 0.92);
                border: 1px solid rgba(255, 255, 255, 0.14);
                border-radius: 22px;
            }
            """
        )

        container_layout = QVBoxLayout(self.container)
        container_layout.setContentsMargins(16, 10, 16, 10)
        container_layout.setSpacing(6)

        # 1. Top Row: Status Dot, State Label, Audio Level Bar
        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        self.status_dot = QLabel(self.container)
        self.status_dot.setFixedSize(12, 12)
        self._update_dot_color("#58a6ff")

        self.status_label = QLabel("broski (idle)", self.container)
        self.status_label.setStyleSheet("color: #e6edf3; font-weight: bold; font-size: 13px;")

        self.level_bar = QProgressBar(self.container)
        self.level_bar.setFixedSize(60, 6)
        self.level_bar.setTextVisible(False)
        self.level_bar.setRange(0, 100)
        self.level_bar.setValue(0)
        self.level_bar.setStyleSheet(
            """
            QProgressBar {
                background-color: rgba(255, 255, 255, 0.1);
                border-radius: 3px;
                border: none;
            }
            QProgressBar::chunk {
                background-color: #3fb950;
                border-radius: 3px;
            }
            """
        )

        top_row.addWidget(self.status_dot)
        top_row.addWidget(self.status_label)
        top_row.addStretch()
        top_row.addWidget(self.level_bar)

        container_layout.addLayout(top_row)

        # 2. Subtitle / Transcription Bubble (Collapsed when empty)
        self.subtitle_label = QLabel("", self.container)
        self.subtitle_label.setStyleSheet("color: #8b949e; font-size: 11px;")
        self.subtitle_label.setWordWrap(True)
        self.subtitle_label.setVisible(False)
        container_layout.addWidget(self.subtitle_label)

        # 3. Security Confirmation Banner (Hidden by default)
        self.confirm_frame = QFrame(self.container)
        self.confirm_frame.setObjectName("confirmFrame")
        self.confirm_frame.setStyleSheet(
            """
            #confirmFrame {
                background-color: rgba(248, 81, 73, 0.15);
                border: 1px solid rgba(248, 81, 73, 0.4);
                border-radius: 12px;
                padding: 4px;
            }
            QPushButton {
                padding: 4px 10px;
                border-radius: 6px;
                font-size: 11px;
                font-weight: bold;
            }
            #btnApprove {
                background-color: #238636;
                color: white;
                border: none;
            }
            #btnApprove:hover {
                background-color: #2ea043;
            }
            #btnDeny {
                background-color: #da3633;
                color: white;
                border: none;
            }
            #btnDeny:hover {
                background-color: #f85149;
            }
            """
        )
        confirm_layout = QVBoxLayout(self.confirm_frame)
        confirm_layout.setContentsMargins(8, 6, 8, 6)
        confirm_layout.setSpacing(6)

        self.confirm_text = QLabel("Action requires approval", self.confirm_frame)
        self.confirm_text.setStyleSheet("color: #f85149; font-size: 11px; font-weight: bold;")
        self.confirm_text.setWordWrap(True)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        self.btn_approve = QPushButton("Approve (Voice: 'Confirm')", self.confirm_frame)
        self.btn_approve.setObjectName("btnApprove")
        self.btn_approve.clicked.connect(self._on_approve_clicked)

        self.btn_deny = QPushButton("Deny (Voice: 'Cancel')", self.confirm_frame)
        self.btn_deny.setObjectName("btnDeny")
        self.btn_deny.clicked.connect(self._on_deny_clicked)

        btn_row.addWidget(self.btn_approve)
        btn_row.addWidget(self.btn_deny)

        confirm_layout.addWidget(self.confirm_text)
        confirm_layout.addLayout(btn_row)

        self.confirm_frame.setVisible(False)
        container_layout.addWidget(self.confirm_frame)

        root_layout.addWidget(self.container)
        self.adjustSize()

    def _connect_signals(self) -> None:
        """Connect incoming Qt signals from sensory and reasoning pipeline."""
        self.signals.state_changed.connect(self.set_state)
        self.signals.audio_level_changed.connect(self.set_audio_level)
        self.signals.transcript_received.connect(self.set_transcript)
        self.signals.assistant_response.connect(self.set_response)
        self.signals.confirmation_requested.connect(self.show_confirmation_request)
        self.signals.confirmation_resolved.connect(self.hide_confirmation)
        self.signals.status_message.connect(self.set_status_text)
        self.signals.hud_visibility_toggled.connect(self.toggle_visibility)

    def _update_dot_color(self, hex_color: str) -> None:
        self.status_dot.setStyleSheet(
            f"background-color: {hex_color}; border-radius: 6px; border: none;"
        )

    # -----------------------------------------------------------------------
    # State & Visual Updates
    # -----------------------------------------------------------------------
    def set_state(self, state_str: str) -> None:
        """Update visual badge and indicator dot for assistant state transitions."""
        try:
            state = AssistantUIState(state_str)
        except ValueError:
            state = AssistantUIState.IDLE

        self._current_state = state

        if state == AssistantUIState.IDLE:
            self._update_dot_color("#58a6ff")
            self.status_label.setText("broski (idle)")
        elif state == AssistantUIState.LISTENING:
            self._update_dot_color("#3fb950")
            self.status_label.setText("listening...")
        elif state == AssistantUIState.PROCESSING:
            self._update_dot_color("#d29922")
            self.status_label.setText("thinking...")
        elif state == AssistantUIState.SPEAKING:
            self._update_dot_color("#bc8cff")
            self.status_label.setText("speaking...")
        elif state == AssistantUIState.DICTATING:
            self._update_dot_color("#f0883e")
            self.status_label.setText("dictating...")
        elif state == AssistantUIState.CONFIRMING:
            self._update_dot_color("#f85149")
            self.status_label.setText("confirm required")

        self.adjustSize()

    def set_audio_level(self, rms: float, normalized: float) -> None:
        """Update live audio VU volume meter bar (0 to 100)."""
        pct = int(min(max(normalized, 0.0), 1.0) * 100)
        self.level_bar.setValue(pct)

    def set_transcript(self, text: str) -> None:
        """Display recognized speech transcript in subtitle bubble."""
        if text:
            self.subtitle_label.setText(f"You: \"{text}\"")
            self.subtitle_label.setVisible(True)
        else:
            self.subtitle_label.setVisible(False)
        self.adjustSize()

    def set_response(self, text: str) -> None:
        """Display assistant spoken reply preview in subtitle bubble."""
        if text:
            preview = text if len(text) <= 90 else f"{text[:87]}..."
            self.subtitle_label.setText(f"Broski: \"{preview}\"")
            self.subtitle_label.setVisible(True)
        else:
            self.subtitle_label.setVisible(False)
        self.adjustSize()

    def set_status_text(self, text: str) -> None:
        """Update status label explicitly."""
        self.status_label.setText(text)
        self.adjustSize()

    def show_confirmation_request(self, request_id: str, tool_name: str, reason: str) -> None:
        """Display security confirmation request banner with Approve/Deny buttons."""
        self._current_request_id = request_id
        self.confirm_text.setText(f"Authorize '{tool_name}'?\n{reason}")
        self.confirm_frame.setVisible(True)
        self.set_state(AssistantUIState.CONFIRMING.value)
        self.adjustSize()

    def hide_confirmation(self, request_id: str, is_approved: bool) -> None:
        """Hide confirmation banner after user decision."""
        if self._current_request_id == request_id or not self._current_request_id:
            self.confirm_frame.setVisible(False)
            self._current_request_id = None
            self.set_state(AssistantUIState.IDLE.value)
            self.adjustSize()

    def _on_approve_clicked(self) -> None:
        if self._current_request_id:
            self.signals.confirmation_resolved.emit(self._current_request_id, True)

    def _on_deny_clicked(self) -> None:
        if self._current_request_id:
            self.signals.confirmation_resolved.emit(self._current_request_id, False)

    def toggle_visibility(self, visible: bool) -> None:
        self.setVisible(visible)

    # -----------------------------------------------------------------------
    # Non-Intrusive Window Movement
    # -----------------------------------------------------------------------
    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if event.buttons() == Qt.MouseButton.LeftButton and self._drag_position is not None:
            self.move(event.globalPosition().toPoint() - self._drag_position)
            event.accept()

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_position = None
        event.accept()
