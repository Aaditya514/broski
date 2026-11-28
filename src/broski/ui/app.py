"""Unified Desktop Application Coordinator integrating voice sensory pipeline with PySide6 UI."""

from __future__ import annotations

import logging
import threading

from PySide6.QtCore import QObject
from PySide6.QtWidgets import QApplication

from broski.audio.barge_in import BargeInMode
from broski.audio.capture import auto_select_device
from broski.audio.pipeline import AudioPipelineCoordinator, PipelineState
from broski.audio.player import (
    AudioPlayer,
    find_default_or_headset_output_device,
)
from broski.audio.tts import PiperSynthesizer
from broski.brain.client import GeminiBrainClient
from broski.brain.prompts import clean_for_speech
from broski.brain.router import IntentRouter, IntentType
from broski.config import Settings, get_settings
from broski.memory.store import MemoryStore
from broski.system.apps import AppLauncher
from broski.system.injector import ActiveWindowInjector
from broski.tools import (
    BrowserNavigator,
    BrowserOpenUrlTool,
    BrowserReadWebpageTool,
    BrowserSearchTool,
    GitBranchTool,
    GitCommitTool,
    GitDiffTool,
    GitInspector,
    GitLogTool,
    GitPushTool,
    GitStatusTool,
    ObsidianAppendDailyNoteTool,
    ObsidianClient,
    ObsidianCreateNoteTool,
    ObsidianReadDailyNoteTool,
    ObsidianReadNoteTool,
    ObsidianSearchNotesTool,
    SecurityConfirmationManager,
    ToolRegistry,
)
from broski.ui.hud import FloatingHUDWidget
from broski.ui.signals import AssistantUIState, BroskiUISignals
from broski.ui.tray import BroskiTrayIcon

logger = logging.getLogger("broski.ui.app")


class BroskiApplication(QObject):
    """Main application lifecycle controller managing voice threads and PySide6 UI."""

    def __init__(self, settings: Settings | None = None) -> None:
        super().__init__()
        self.settings = settings or get_settings()

        self.signals = BroskiUISignals()
        self.hud: FloatingHUDWidget | None = None
        self.tray: BroskiTrayIcon | None = None

        self.coordinator: AudioPipelineCoordinator | None = None
        self.synth: PiperSynthesizer | None = None
        self.player: AudioPlayer | None = None
        self.tool_registry: ToolRegistry | None = None
        self.intent_router: IntentRouter | None = None
        self.app_launcher: AppLauncher | None = None
        self.injector: ActiveWindowInjector | None = None
        self.brain_client: GeminiBrainClient | None = None

        self.conversation_history: list[dict[str, str]] = []
        self.dictation_mode: bool = False

    def setup_ui(self) -> None:
        """Instantiate HUD pill and system tray icon."""
        self.hud = FloatingHUDWidget(signals=self.signals)
        self.tray = BroskiTrayIcon(signals=self.signals)

        # Connect user GUI decisions back to security manager
        self.signals.confirmation_resolved.connect(self._on_gui_confirmation)
        self.signals.dictation_mode_toggled.connect(self._set_dictation_mode)

        # Center HUD horizontally at the bottom of the screen
        screen = QApplication.primaryScreen()
        if screen:
            screen_geo = screen.availableGeometry()
            hud_size = self.hud.sizeHint()
            x = (screen_geo.width() - hud_size.width()) // 2
            y = screen_geo.height() - hud_size.height() - 50
            self.hud.move(screen_geo.x() + x, screen_geo.y() + y)

        self.hud.show()
        self.tray.show()

    def setup_voice_pipeline(self) -> None:
        """Initialize all sensory, speech, and reasoning subsystems."""
        # Detect audio endpoints
        in_idx, _ = auto_select_device(self.settings.audio.input_device_index)
        self.settings.audio.input_device_index = in_idx

        out_idx, _ = find_default_or_headset_output_device(self.settings.audio.output_device_index)
        self.settings.audio.output_device_index = out_idx

        # Neural TTS & Audio Player
        self.synth = PiperSynthesizer(
            voice_name=self.settings.audio.piper_voice_name,
            length_scale=self.settings.audio.piper_length_scale,
            auto_load=True,
        )
        self.player = AudioPlayer(
            device_index=out_idx,
            sample_rate=self.synth.sample_rate,
            channels=2,
        )

        # Reasoning & Tool Registry
        try:
            self.brain_client = GeminiBrainClient()
        except Exception:  # noqa: BLE001
            self.brain_client = None

        store = MemoryStore()
        try:
            import asyncio

            asyncio.run(store.initialize())
        except Exception as exc:  # noqa: BLE001
            logger.debug("Memory store initialization error: %s", exc)

        self.app_launcher = AppLauncher(store=store)
        self.injector = ActiveWindowInjector()

        conf_manager = SecurityConfirmationManager()
        self.tool_registry = ToolRegistry(confirmation_manager=conf_manager)

        # Register tools
        obsidian_client = ObsidianClient()
        self.tool_registry.register(ObsidianReadDailyNoteTool(client=obsidian_client))
        self.tool_registry.register(ObsidianAppendDailyNoteTool(client=obsidian_client))
        self.tool_registry.register(ObsidianReadNoteTool(client=obsidian_client))
        self.tool_registry.register(ObsidianSearchNotesTool(client=obsidian_client))
        self.tool_registry.register(ObsidianCreateNoteTool(client=obsidian_client))

        git_inspector = GitInspector()
        self.tool_registry.register(GitStatusTool(inspector=git_inspector))
        self.tool_registry.register(GitDiffTool(inspector=git_inspector))
        self.tool_registry.register(GitLogTool(inspector=git_inspector))
        self.tool_registry.register(GitBranchTool(inspector=git_inspector))
        self.tool_registry.register(GitCommitTool(inspector=git_inspector))
        self.tool_registry.register(GitPushTool(inspector=git_inspector))

        browser_nav = BrowserNavigator()
        self.tool_registry.register(BrowserOpenUrlTool(navigator=browser_nav))
        self.tool_registry.register(BrowserSearchTool(navigator=browser_nav))
        self.tool_registry.register(BrowserReadWebpageTool(navigator=browser_nav))

        self.intent_router = IntentRouter(
            app_launcher=self.app_launcher,
            brain_client=self.brain_client,
            tool_registry=self.tool_registry,
        )

        # Wire coordinator callbacks to Qt Signals
        self.coordinator = AudioPipelineCoordinator(
            settings=self.settings,
            player=self.player,
            on_wake_word=self._on_wake_word,
            on_speech_start=self._on_speech_start,
            on_speech_end=self._on_speech_end,
            on_transcript=self._on_transcript,
            on_audio_level=self._on_audio_level,
            on_barge_in=self._on_barge_in,
        )
        self.coordinator.barge_in.mode = BargeInMode.HYBRID

    def start(self) -> None:
        """Start sensory audio stream in a daemon thread."""
        if self.coordinator:
            t = threading.Thread(target=self.coordinator.start, daemon=True)
            t.start()
            self.signals.state_changed.emit(AssistantUIState.IDLE.value)

    # -----------------------------------------------------------------------
    # Coordinator -> Qt Signal Dispatchers
    # -----------------------------------------------------------------------
    def _on_wake_word(self, score: float) -> None:
        self.signals.state_changed.emit(AssistantUIState.LISTENING.value)

    def _on_speech_start(self) -> None:
        self.signals.state_changed.emit(
            AssistantUIState.DICTATING.value if self.dictation_mode else AssistantUIState.LISTENING.value
        )

    def _on_speech_end(self) -> None:
        self.signals.state_changed.emit(AssistantUIState.PROCESSING.value)

    def _on_barge_in(self) -> None:
        self.signals.state_changed.emit(AssistantUIState.LISTENING.value)

    def _on_audio_level(self, rms: float, val: float) -> None:
        norm = min(max(rms / 2500.0, 0.0), 1.0)
        self.signals.audio_level_changed.emit(rms, norm)

    def _on_transcript(self, transcript: str) -> None:
        self.signals.transcript_received.emit(transcript)

        # If continuous dictation is active
        if self.dictation_mode and self.injector:
            self.injector.inject_text(transcript, enter_after=False)
            self.signals.state_changed.emit(AssistantUIState.IDLE.value)
            return

        if not self.intent_router or not self.tool_registry:
            return

        intent_res = self.intent_router.route(transcript, context=self.conversation_history)

        response = ""
        if intent_res.intent == IntentType.SYSTEM_COMMAND and intent_res.action == "open_app":
            query = intent_res.payload or intent_res.target
            if query and self.app_launcher:
                res = self.app_launcher.launch(query)
                response = res.message
        elif intent_res.intent == IntentType.DICTATION and self.injector:
            text_to_dictate = intent_res.payload or transcript
            inj_res = self.injector.inject_text(text_to_dictate)
            response = "Typed into active window, got you bro!" if inj_res.success else "Couldn't type that in bro."
        elif intent_res.intent == IntentType.TOOL_EXECUTION and intent_res.action:
            tool_name = intent_res.action
            tool_args = intent_res.tool_args or {}
            try:
                import asyncio

                tool_res = asyncio.run(self.tool_registry.execute(tool_name, tool_args))
                response = tool_res.message
                if "pending_confirmation" in str(tool_res.output):
                    req_id = tool_res.output.get("confirmation_id", "")
                    self.signals.confirmation_requested.emit(req_id, tool_name, "Requires authorization.")
            except Exception as exc:  # noqa: BLE001
                response = f"Tool execution failed bro: {exc}"
        elif intent_res.intent == IntentType.CONFIRMATION:
            pending = self.tool_registry.confirmation_manager.get_pending_requests()
            if pending:
                latest_req = pending[-1]
                is_approved = intent_res.action == "approve"
                self.tool_registry.confirmation_manager.confirm(latest_req.request_id, approved=is_approved)
                if is_approved:
                    import asyncio

                    exec_res = asyncio.run(
                        self.tool_registry.execute(
                            latest_req.tool_name,
                            latest_req.args,
                            confirmation_id=latest_req.request_id,
                        )
                    )
                    response = f"Confirmed bro! {exec_res.message}"
                else:
                    response = f"Cancelled '{latest_req.tool_name}', got you bro."
                self.signals.confirmation_resolved.emit(latest_req.request_id, is_approved)
            else:
                response = "No pending actions to confirm right now, bro."
        elif intent_res.intent == IntentType.DISAMBIGUATION:
            response = intent_res.payload or "Which one did you want bro?"
        else:
            if self.brain_client and self.brain_client.is_configured:
                try:
                    response = self.brain_client.chat(transcript)
                except Exception:  # noqa: BLE001
                    response = "I'm right here bro, what's on your mind?"
            else:
                response = "Cloud Brain is offline right now, bro."

        # Emit assistant response
        self.signals.assistant_response.emit(response)
        self.conversation_history.append({"role": "user", "text": transcript})
        self.conversation_history.append({"role": "assistant", "text": response})

        # Synthesize speech
        clean_msg = clean_for_speech(response)
        if self.synth and self.player and self.coordinator:
            self.coordinator._set_state(PipelineState.SPEAKING)
            self.signals.state_changed.emit(AssistantUIState.SPEAKING.value)
            for chunk in self.synth.synthesize_stream(clean_msg):
                if self.coordinator.state != PipelineState.SPEAKING:
                    break
                self.player.play_chunk(chunk, sample_rate=self.synth.sample_rate)

        self.signals.state_changed.emit(AssistantUIState.IDLE.value)

    def _on_gui_confirmation(self, request_id: str, is_approved: bool) -> None:
        if self.tool_registry:
            self.tool_registry.confirmation_manager.confirm(request_id, approved=is_approved)
            if is_approved:
                req = self.tool_registry.confirmation_manager.get_request(request_id)
                if req:
                    import asyncio

                    asyncio.run(
                        self.tool_registry.execute(
                            req.tool_name,
                            req.args,
                            confirmation_id=request_id,
                        )
                    )

    def _set_dictation_mode(self, active: bool) -> None:
        self.dictation_mode = active
        self.signals.state_changed.emit(
            AssistantUIState.DICTATING.value if active else AssistantUIState.IDLE.value
        )
