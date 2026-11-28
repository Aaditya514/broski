"""PySide6 Modern Desktop User Interface subsystem for broski.

Provides a translucent floating HUD status pill, system tray menu controls,
and thread-safe Qt Signal dispatch connecting the audio sensory pipeline.
"""

from broski.ui.hud import FloatingHUDWidget
from broski.ui.signals import AssistantUIState, BroskiUISignals
from broski.ui.tray import BroskiTrayIcon

__all__ = [
    "AssistantUIState",
    "BroskiTrayIcon",
    "BroskiUISignals",
    "FloatingHUDWidget",
]
