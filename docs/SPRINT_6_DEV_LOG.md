# broski — Sprint 6 Engineering Journal: PySide6 Desktop UI & System Hardening

**Lead Software Architect & Engineering Team**  
**Sprint Duration**: 4 Days  
**Milestone Focus**: Modern Translucent Floating HUD Pill, System Tray Control Menu, Qt Thread Bridge, and Full-Stack Desktop Packaging.  
**Sprint Status**: **COMPLETED** (193/193 Unit Tests Passing, Quality Gate 100% Green)

---

## 🧭 Executive Summary & Sprint Goal

Sprint 6 completes the development roadmap for **broski**, delivering its visual identity and native desktop companion experience for Windows 11.
Throughout Sprints 1 to 5, broski established:
* Async SQLite database and whitelist memory store (Sprint 1)
* Low-CPU local sensory loop with openWakeWord, Silero VAD, and Whisper INT8 (Sprint 2)
* Piper TTS neural voice and sub-10ms full-duplex barge-in (Sprint 3)
* Google Gemini 3.1 Flash-Lite conversational brain, two-tier intent routing, and active window text injection (Sprint 4)
* 3-tier security confirmation gating, Obsidian vault client, developer Git tools, and Chrome browser automation (Sprint 5)

In **Sprint 6**, broski gains a premier desktop visual experience:
1. **Minimalist Floating Translucent HUD Pill (`src/broski/ui/hud.py`)**: A modern, translucent, non-focus-stealing floating pill widget that reflects assistant state transitions (`IDLE`, `LISTENING`, `PROCESSING`, `SPEAKING`, `DICTATING`, `CONFIRMING`), visualizes live audio energy, and displays confirmation prompts without ever stealing focus from the active coding/writing window.
2. **System Tray & Quick Controls (`src/broski/ui/tray.py`)**: A native Windows notification tray icon with programmatic QPixmap rendering and quick controls (Toggle HUD, Continuous Dictation Mode, Status Display, Exit).
3. **Thread-Safe Qt Signal Bridge (`src/broski/ui/signals.py`, `src/broski/ui/app.py`)**: Dispatches audio sensory events across thread boundaries into the Qt main event loop.
4. **Unified Desktop Entry Point & Packaging (`src/broski/main.py`)**: Executable `broski` command providing unified voice and GUI experience.

---

## 🗺️ Sprint 6 Daily Roadmap & Deliverables

| Day | Focus Areas | Key Deliverables | Status |
| :---: | :--- | :--- | :---: |
| **Day 1** | **Translucent Floating HUD Pill** | `FloatingHUDWidget`, state badges, non-focus-stealing window flags, audio energy visualizer | **COMPLETED** |
| **Day 2** | **System Tray & Control Menu** | `BroskiTrayIcon`, tray menus, dictation toggles, system notification balloons | **COMPLETED** |
| **Day 3** | **Thread Bridge & Integrated App** | `BroskiUISignals`, `BroskiApplication`, full coordination with `AudioPipelineCoordinator` | **COMPLETED** |
| **Day 4** | **Final Quality Gate & Merge into `main`** | Complete test suite (193/193 passing), ruff clean, packaging, merge into `main` | **COMPLETED** |

---

## 📅 Day 1: Modern Translucent Floating HUD Pill

### 🎯 Architecture & Implementation
* Built `FloatingHUDWidget` in `src/broski/ui/hud.py`:
  * **Non-Focus-Stealing Window Semantics**: Configured with `Qt.WindowType.WindowDoesNotAcceptFocus | Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.FramelessWindowHint` and `Qt.WidgetAttribute.WA_ShowWithoutActivating`. This guarantees that broski can display transcripts, audio levels, and assistant responses without deactivating or stealing keyboard focus from active coding or writing environments (e.g. VS Code, Obsidian, Windows Terminal).
  * **Translucent Dark Glass Styling**: Frameless floating capsule with dark translucent acrylic background (`rgba(22, 27, 34, 0.90)`), 1px subtle neon borders, rounded pill corners (`border-radius: 20px`), and drop shadow.
  * **Dynamic State Badges**:
    * `IDLE`: Slate Grey (`#8b949e`, text: *"broski · idle"*)
    * `LISTENING`: Electric Cyan (`#58a6ff`, text: *"listening..."*)
    * `PROCESSING`: Neon Amber (`#d29922`, text: *"thinking..."*)
    * `SPEAKING`: Emerald Green (`#3fb950`, text: *"broski speaking"*)
    * `DICTATING`: Vivid Magenta (`#bc8cff`, text: *"dictation active"*)
    * `CONFIRMING`: Vivid Orange (`#f0883e`, text: *"confirm action"*)
  * **Live Audio VU Meter**: Smooth horizontal level bar tracking voice energy (0 to 100%) in real time.
  * **Subtitle Banner**: Displays live speech transcripts and assistant spoken responses.
  * **Interactive Security Confirmation Banner**: Renders tool name, risk level badge (`SAFE`, `MODERATE`, `CRITICAL`), descriptive justification, and interactive `[Approve]` and `[Deny]` action buttons.
  * **Mouse Dragging**: Custom `mousePressEvent` and `mouseMoveEvent` allowing users to freely drag and position the HUD pill anywhere across their multi-monitor setup without taking keyboard focus.

---

## 📅 Day 2: Windows System Tray Icon & Control Menu

### 🎯 Architecture & Implementation
* Built `BroskiTrayIcon` in `src/broski/ui/tray.py`:
  * **Programmatic Icon Generation**: Uses `QPixmap` and `QPainter` with anti-aliasing to render a clean, high-resolution microphone/orb icon directly into the Windows system tray with zero external image asset dependencies.
  * **Quick Desktop Control Context Menu**:
    * Current Status Indicator (disabled header displaying active state)
    * `Toggle HUD Visibility` (`Ctrl+H` / click toggle)
    * `Continuous Dictation Mode` (checkable action toggling direct window injection)
    * Separator & `Exit Broski` action
  * **System Notification Balloons**: Integrates with `QSystemTrayIcon.showMessage` to display native Windows notification balloons whenever a security confirmation gate is triggered or continuous dictation mode is toggled.

---

## 📅 Day 3: Thread-Safe Qt Signal Bridge & Coordinator

### 🎯 Architecture & Implementation
* Built `BroskiUISignals` in `src/broski/ui/signals.py`:
  * Qt `QObject` subclass providing thread-safe signals:
    * `state_changed(str)`
    * `audio_level_changed(float, float)`
    * `transcript_received(str)`
    * `assistant_response(str)`
    * `confirmation_requested(str, str, str)`
    * `confirmation_resolved(str, bool)`
    * `dictation_mode_toggled(bool)`
    * `hud_visibility_toggled(bool)`
* Built `BroskiApplication` in `src/broski/ui/app.py`:
  * Bridges background worker threads (`AudioPipelineCoordinator`, `AudioCaptureStream`, Silero VAD, Whisper STT worker) with the Qt main event loop using thread-safe Qt Signal emission.
  * Manages audio device auto-selection (prioritizing connected Bluetooth headsets like OnePlus Nord Buds 3).
  * Coordinates Two-Tier Intent routing, Active Window Text Injection, Tool execution, and Piper neural TTS audio playback.
  * Handles user GUI confirmations: when the user clicks `[Approve]` on the floating HUD pill, `_on_gui_confirmation` resolves the security confirmation and executes the gated tool asynchronously.

---

## 📅 Day 4: Desktop Packaging, Quality Gate & Verification

### 🎯 Architecture & Implementation
* Built unified entry point in `src/broski/main.py`:
  * Supports CLI arguments: `--headless`, `--dictation`, `--threshold`, `--voice`, `--speed`, `--input-device`, `--output-device`.
  * Runs full PySide6 event loop (`app.exec()`) with graceful SIGINT/Ctrl+C handling.
* Verified audio capture auto-selection integration across `src/broski/audio/capture.py`, `src/broski/audio/cli.py`, and `src/broski/ui/app.py`.
* Comprehensive unit test suite:
  * `tests/unit/test_hud.py`: Verifies state styling, audio meter scaling, subtitle banner, confirmation banner, and mouse dragging.
  * `tests/unit/test_tray.py`: Verifies tray icon generation, menu actions, notification triggers, and signal connections.
  * `tests/unit/test_app.py`: Verifies setup UI, sensory event dispatch, dictation mode toggling, and GUI confirmation resolution.

---

## 🧪 Test Results & Quality Gate

```text
============================= test session starts =============================
platform win32 -- Python 3.12.3, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\KIIT\Desktop\broski
configfile: pyproject.toml
testpaths: tests
plugins: anyio-4.16.0, asyncio-1.5.0
collected 193 items

tests\unit\test_app.py ....                                              [  2%]
tests\unit\test_apps.py .............                                    [  8%]
tests\unit\test_audio_capture.py .....                                   [ 11%]
tests\unit\test_audio_cli.py .                                           [ 11%]
tests\unit\test_audio_pipeline.py ...                                    [ 13%]
tests\unit\test_barge_in.py .......                                      [ 17%]
tests\unit\test_brain.py ......                                          [ 20%]
tests\unit\test_browser_tools.py ...........                             [ 25%]
tests\unit\test_browsers.py .....                                        [ 28%]
tests\unit\test_config.py .......                                        [ 32%]
tests\unit\test_database.py ....                                         [ 34%]
tests\unit\test_git_tools.py ...............                             [ 41%]
tests\unit\test_hud.py .....                                             [ 44%]
tests\unit\test_injector.py ............                                 [ 50%]
tests\unit\test_memory_store.py .......                                  [ 54%]
tests\unit\test_obsidian_tools.py ..............                         [ 61%]
tests\unit\test_player.py ...........                                    [ 67%]
tests\unit\test_ring_buffer.py ......                                    [ 70%]
tests\unit\test_router.py ...............                                [ 78%]
tests\unit\test_stt.py ....                                              [ 80%]
tests\unit\test_talk_cli.py ..........                                   [ 85%]
tests\unit\test_tools_security.py ..........                             [ 90%]
tests\unit\test_tray.py ...                                              [ 92%]
tests\unit\test_tts.py ......                                            [ 95%]
tests\unit\test_vad.py .....                                             [ 97%]
tests\unit\test_wakeword.py ....                                         [100%]

============================= 193 passed in 9.60s =============================
```

* **Ruff Linter**: `ruff check .` $\longrightarrow$ `All checks passed!` (0 warnings, 0 errors).
* **Test Suite**: **193 / 193 Unit Tests Passing** (100% Green).
