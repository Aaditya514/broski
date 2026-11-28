"""Thread-safe Qt signal bridge for dispatching sensory and tool events to the UI."""

from __future__ import annotations

from enum import Enum

from PySide6.QtCore import QObject, Signal


class AssistantUIState(str, Enum):
    """Visual states for the floating HUD pill."""

    IDLE = "idle"
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"
    DICTATING = "dictating"
    CONFIRMING = "confirming"


class BroskiUISignals(QObject):
    """Central event dispatching object bridging background workers to the Qt main thread."""

    # Core state transitions (IDLE, LISTENING, PROCESSING, SPEAKING, DICTATING, CONFIRMING)
    state_changed = Signal(str)

    # Real-time audio energy (rms_value, normalized_0_to_1)
    audio_level_changed = Signal(float, float)

    # Speech transcriptions and spoken responses
    transcript_received = Signal(str)
    assistant_response = Signal(str)

    # Security confirmation requests (request_id, tool_name, reason)
    confirmation_requested = Signal(str, str, str)
    # Security confirmation user decisions (request_id, is_approved)
    confirmation_resolved = Signal(str, bool)

    # Status notifications & tool executions (tool_name, success, summary)
    tool_executed = Signal(str, bool, str)
    status_message = Signal(str)

    # UI visibility toggles
    hud_visibility_toggled = Signal(bool)
    dictation_mode_toggled = Signal(bool)
