from __future__ import annotations

import asyncio
import struct
import logging
import os
from pathlib import Path
import queue
import re
import shutil
import subprocess
import threading
import time
from dataclasses import dataclass
from enum import Enum

from mobi.config import LiveConversationConfig, MOBI_SYSTEM_PROMPT
from mobi.utils import load_env_file


class LiveEventType(str, Enum):
    INPUT_TEXT = "input_text"
    OUTPUT_TEXT = "output_text"
    SPEAKING_STARTED = "speaking_started"
    SPEAKING_ENDED = "speaking_ended"
    ERROR = "error"
    STOPPED = "stopped"


class MicNoiseGate:
    """Keep PCM timing intact while suppressing quiet input between phrases."""

    def __init__(self, threshold: int, hold_ms: int = 300):
        self.threshold = max(0, threshold)
        self.hold_samples = int(16000 * hold_ms / 1000)
        self.remaining = 0

    def process(self, pcm: bytes) -> bytes:
        count = len(pcm) // 2
        if not count or not self.threshold:
            return pcm
        samples = struct.unpack(f"<{count}h", pcm)
        rms = (sum(sample * sample for sample in samples) / count) ** 0.5
        if rms >= self.threshold:
            self.remaining = self.hold_samples
            return pcm
        if self.remaining > 0:
            self.remaining = max(0, self.remaining - count)
            return pcm
        return bytes(len(pcm))


@dataclass(frozen=True)
class LiveEvent:
    type: LiveEventType
    text: str = ""


def normalize_spoken_command(text: str) -> str:
    return "".join(ch for ch in text if ch.isalnum())


def is_rps_command(text: str) -> bool:
    normalized = normalize_spoken_command(text)
    aliases = ("가위바위보", "가위바이보", "가위바위뽀", "가위바위포", "가위바위봐", "가위바위부")
    return any(alias in normalized for alias in aliases)


def is_song_request(text: str) -> bool:
    normalized = normalize_spoken_command(text)
    return "노래" in normalized and any(
        word in normalized for word in ("불러", "틀어", "들려", "재생")
    )


def song_choice_from_text(text: str) -> int | None:
    normalized = normalize_spoken_command(text)
    if any(word in normalized for word in ("1번", "일번", "일본", "첫번째", "첫째", "신스", "팝", "베이스")):
        return 1
    if any(word in normalized for word in ("2번", "이번", "이반", "두번째", "둘째", "정통힙합", "정통")):
        return 2
    if any(word in normalized for word in ("3번", "삼번", "세번째", "셋째", "신나는힙합", "신나는")):
        return 3
    return None


def is_allowed_speaker_name(name: str) -> bool:
    lowered = name.lower()
    if "hdmi" in lowered or "vc4" in lowered:
        return False
    return any(keyword in lowered for keyword in ("usb", "bluez", "bluetooth", "bt", "headset", "speaker", "device"))


def find_first_capture_device() -> str | None:
    try:
        result = subprocess.run(["arecord", "-l"], check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    for line in result.stdout.splitlines():
        match = re.search(r"card\s+(\d+):.*device\s+(\d+):", line)
        if match:
            return f"plughw:{match.group(1)},{match.group(2)}"
    return None


def find_pipewire_playback_target() -> str | None:
    try:
        result = subprocess.run(["wpctl", "status"], check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError):
        result = None

    if result is not None:
        in_sinks = False
        for line in result.stdout.splitlines():
            stripped = line.strip()
            if stripped.endswith("Sinks:"):
                in_sinks = True
                continue
            if in_sinks and stripped.endswith(":") and not stripped.endswith("Sinks:"):
                in_sinks = False
            if not in_sinks:
                continue
            match = re.search(r".*?\*?\s*(\d+)\.\s+(.+?)(?:\s+\[|$)", stripped)
            if match and is_allowed_speaker_name(match.group(2)):
                return match.group(1)

    try:
        pactl = subprocess.run(["pactl", "list", "sinks", "short"], check=True, capture_output=True, text=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    for line in pactl.stdout.splitlines():
        parts = line.split()
        if len(parts) >= 2 and is_allowed_speaker_name(parts[1]):
            return parts[1]
    return None


class GeminiLiveController:
    def __init__(self, config: LiveConversationConfig, mock: bool = False):
        self.logger = logging.getLogger("mobi.live")
        self.config = config
        self.mock = mock
        self._thread: threading.Thread | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._stop_event: asyncio.Event | None = None
        self._mic_muted = threading.Event()
        self._running = threading.Event()
        self._speaking = threading.Event()
        self._local_audio_playing = threading.Event()
        self._stop_local_audio_requested = threading.Event()
        self._discard_model_turn = threading.Event()
        self._events: queue.Queue[LiveEvent] = queue.Queue()
        self._say_queue: queue.Queue[str] = queue.Queue()
        self._audio_file_queue: queue.Queue[str] = queue.Queue()
        self._current_file_player: asyncio.subprocess.Process | None = None
        self._current_stream_player: asyncio.subprocess.Process | None = None
        self._local_audio_started_at: float | None = None
        self._last_local_audio_duration_s = 0.0
        self._song_choice_until = 0.0
        self._suppress_output_until = 0.0
        self.last_activity_at = time.monotonic()

    @property
    def running(self) -> bool:
        return self._running.is_set()

    @property
    def speaking(self) -> bool:
        return self._speaking.is_set()

    @property
    def mic_muted(self) -> bool:
        return self._mic_muted.is_set()

    @property
    def local_audio_playing(self) -> bool:
        return self._local_audio_playing.is_set()

    @property
    def last_local_audio_duration_s(self) -> float:
        return self._last_local_audio_duration_s

    def mark_activity(self, now: float | None = None) -> None:
        self.last_activity_at = now if now is not None else time.monotonic()

    def start(self, intro_text: str | None = None) -> None:
        if self.mock or not self.config.enabled or self.running:
            self.logger.info(
                "Live start skipped: mock=%s enabled=%s running=%s",
                self.mock, self.config.enabled, self.running,
            )
            return
        self.last_activity_at = time.monotonic()
        self._mic_muted.clear()
        self._speaking.clear()
        self._song_choice_until = 0.0
        self._suppress_output_until = 0.0
        while True:
            try:
                self._events.get_nowait()
            except queue.Empty:
                break
        if intro_text:
            self._say_queue.put(intro_text)
        self._thread = threading.Thread(target=self._thread_main, name="mobi-gemini-live", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self.stop_local_audio()
        if self._loop is not None and self._stop_event is not None and not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._stop_event.set)

    def join(self, timeout: float = 2.0) -> None:
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=timeout)

    def mute_mic(self, muted: bool) -> None:
        if muted:
            self._mic_muted.set()
            self.mark_activity()
        else:
            self._mic_muted.clear()

    def suppress_output(self, duration_s: float) -> None:
        self._suppress_output_until = max(self._suppress_output_until, time.monotonic() + duration_s)
        self.mark_activity()

    def interrupt_model_output(self, duration_s: float = 2.0) -> None:
        self.suppress_output(duration_s)
        if self._loop is not None and not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._terminate_current_stream_player)
        else:
            self._terminate_current_stream_player()
        if self._speaking.is_set() and not self._local_audio_playing.is_set():
            self._discard_model_turn.set()
            self._speaking.clear()

    def suppress_next_model_turn(self, duration_s: float = 2.0) -> None:
        self._discard_model_turn.set()
        self.interrupt_model_output(duration_s)

    def say(self, text: str) -> None:
        if text:
            self._say_queue.put(text)

    def play_audio_file(self, path: str | Path) -> None:
        audio_path = Path(path)
        if not audio_path.is_absolute():
            audio_path = Path.cwd() / audio_path
        if not audio_path.exists():
            self._events.put(LiveEvent(LiveEventType.ERROR, f"audio file not found: {audio_path}"))
            return
        self._stop_local_audio_requested.clear()
        self._local_audio_playing.set()
        self._audio_file_queue.put(str(audio_path))
        self.mark_activity()

    def stop_local_audio(self) -> None:
        self._stop_local_audio_requested.set()
        while True:
            try:
                self._audio_file_queue.get_nowait()
            except queue.Empty:
                break
        if self._loop is not None and not self._loop.is_closed():
            self._loop.call_soon_threadsafe(self._terminate_current_file_player)
        else:
            self._terminate_current_file_player()
        if self._current_file_player is None and self._local_audio_started_at is None:
            self._speaking.clear()
            self._local_audio_playing.clear()
            self.mark_activity()

    def drain_events(self) -> list[LiveEvent]:
        events: list[LiveEvent] = []
        while True:
            try:
                events.append(self._events.get_nowait())
            except queue.Empty:
                return events

    def _emit(self, event_type: LiveEventType, text: str = "") -> None:
        self.last_activity_at = time.monotonic()
        self._events.put(LiveEvent(event_type, text))

    def _thread_main(self) -> None:
        try:
            asyncio.run(self._run())
        except Exception as exc:
            self.logger.error("Gemini Live session failed: %s", exc)
            self._events.put(LiveEvent(LiveEventType.ERROR, str(exc)))
        finally:
            self._running.clear()
            self._speaking.clear()
            self._discard_model_turn.clear()
            self._events.put(LiveEvent(LiveEventType.STOPPED))

    async def _run(self) -> None:
        load_env_file(self.config.env_file)
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_API_KEY가 없습니다.")

        try:
            from google import genai
            from google.genai import types
        except Exception as exc:
            raise RuntimeError(f"Gemini Live 라이브러리를 불러오지 못했습니다: {exc}") from exc

        record_device = self._resolve_record_device()
        play_target = self._resolve_play_target()
        client = genai.Client(api_key=api_key)

        config = types.LiveConnectConfig(
            response_modalities=[types.Modality.AUDIO],
            system_instruction=MOBI_SYSTEM_PROMPT,
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=self.config.voice)
                )
            ),
            thinking_config=types.ThinkingConfig(thinking_budget=0),
            input_audio_transcription=types.AudioTranscriptionConfig(),
            output_audio_transcription=types.AudioTranscriptionConfig(),
            realtime_input_config=types.RealtimeInputConfig(
                automatic_activity_detection=types.AutomaticActivityDetection(
                    end_of_speech_sensitivity=types.EndSensitivity.END_SENSITIVITY_HIGH,
                    silence_duration_ms=self.config.silence_ms,
                ),
                activity_handling=types.ActivityHandling.NO_INTERRUPTION,
                turn_coverage=types.TurnCoverage.TURN_INCLUDES_ONLY_ACTIVITY,
            ),
        )

        self._loop = asyncio.get_running_loop()
        self._stop_event = asyncio.Event()
        self._running.set()
        arecord = await self._start_arecord(record_device)
        player: asyncio.subprocess.Process | None = None

        self.logger.info("Gemini Live connecting: model=%s voice=%s", self.config.model, self.config.voice)
        async with client.aio.live.connect(model=self.config.model, config=config) as session:
            self.logger.info("Gemini Live connected")

            async def send_mic() -> None:
                chunk_size = int(16000 * 2 * (self.config.chunk_ms / 1000.0))
                gate = MicNoiseGate(self.config.mic_min_rms)
                self.logger.info("Live microphone minimum RMS: %s", self.config.mic_min_rms)
                first_chunk_sent = False
                assert arecord.stdout is not None
                try:
                    while self._stop_event is not None and not self._stop_event.is_set():
                        chunk = await arecord.stdout.read(chunk_size)
                        if not chunk:
                            if self._stop_event is not None and not self._stop_event.is_set():
                                stderr = b""
                                if arecord.stderr is not None:
                                    stderr = await arecord.stderr.read()
                                message = stderr.decode(errors="replace").strip()
                                raise RuntimeError(message or "arecord stopped unexpectedly")
                            return
                        if self._mic_muted.is_set() or self._speaking.is_set() or self._local_audio_playing.is_set():
                            gate.remaining = 0
                            continue
                        chunk = gate.process(chunk)
                        await session.send_realtime_input(audio=types.Blob(data=chunk, mime_type="audio/pcm"))
                        if not first_chunk_sent:
                            self.logger.info("Gemini Live microphone audio sent (first chunk)")
                            first_chunk_sent = True
                finally:
                    try:
                        await session.send_realtime_input(audio_stream_end=True)
                    except Exception:
                        pass

            async def send_text_commands() -> None:
                while self._stop_event is not None and not self._stop_event.is_set():
                    try:
                        text = await asyncio.to_thread(self._say_queue.get, True, 0.1)
                    except queue.Empty:
                        continue
                    await session.send_client_content(
                        turns={"role": "user", "parts": [{"text": f"다음 문장만 그대로 말해. {text}"}]},
                        turn_complete=True,
                    )

            async def play_audio_files() -> None:
                while self._stop_event is not None and not self._stop_event.is_set():
                    try:
                        path = await asyncio.to_thread(self._audio_file_queue.get, True, 0.1)
                    except queue.Empty:
                        continue
                    if self._stop_local_audio_requested.is_set():
                        self._local_audio_playing.clear()
                        self._speaking.clear()
                        self.mark_activity()
                        continue
                    self._speaking.set()
                    self._local_audio_playing.set()
                    self._emit(LiveEventType.SPEAKING_STARTED)
                    playback_started_at = time.monotonic()
                    self._local_audio_started_at = playback_started_at
                    try:
                        self.logger.info("playing local audio file: %s", path)
                        file_player = await self._start_file_player(play_target, path)
                        self._current_file_player = file_player
                        if self._stop_local_audio_requested.is_set():
                            file_player.terminate()
                        await file_player.wait()
                        if file_player.returncode and not self._stop_local_audio_requested.is_set():
                            stderr = b""
                            if file_player.stderr is not None:
                                stderr = await file_player.stderr.read()
                            message = stderr.decode(errors="replace").strip()
                            self._emit(
                                LiveEventType.ERROR,
                                message or f"audio playback failed ({file_player.returncode}): {path}",
                            )
                    finally:
                        playback_finished_at = time.monotonic()
                        played_duration = max(0.0, playback_finished_at - playback_started_at)
                        self._last_local_audio_duration_s = played_duration
                        self._local_audio_started_at = None
                        self._current_file_player = None
                        self._local_audio_playing.clear()
                        self._speaking.clear()
                        self.mark_activity(playback_finished_at)
                        self.logger.info(
                            "local audio finished: played=%.2fs interrupted=%s",
                            played_duration,
                            self._stop_local_audio_requested.is_set(),
                        )
                        self._emit(LiveEventType.SPEAKING_ENDED)

            async def receive_and_play() -> None:
                nonlocal player
                while self._stop_event is not None and not self._stop_event.is_set():
                    async for message in session.receive():
                        if self._stop_event is not None and self._stop_event.is_set():
                            break
                        server_content = message.server_content
                        if server_content and server_content.input_transcription:
                            text = server_content.input_transcription.text or ""
                            if text:
                                now = time.monotonic()
                                if is_song_request(text):
                                    self._song_choice_until = now + 20.0
                                song_choice = song_choice_from_text(text)
                                local_song_choice = (
                                    song_choice is not None
                                    and (
                                        now <= self._song_choice_until
                                        or "노래" in normalize_spoken_command(text)
                                    )
                                )
                                if is_rps_command(text):
                                    self.logger.info("intercepting local RPS command before model playback: %s", text)
                                    self._discard_model_turn.set()
                                    self._suppress_output_until = max(
                                        self._suppress_output_until,
                                        now + 2.0,
                                    )
                                if local_song_choice:
                                    self.logger.info(
                                        "intercepting local song choice %s before model playback: %s",
                                        song_choice,
                                        text,
                                    )
                                    self._song_choice_until = 0.0
                                    self._discard_model_turn.set()
                                    self._suppress_output_until = max(
                                        self._suppress_output_until,
                                        now + 2.0,
                                    )
                                self._emit(LiveEventType.INPUT_TEXT, text)
                        discard_output = (
                            self._discard_model_turn.is_set()
                            or self._local_audio_playing.is_set()
                            or time.monotonic() < self._suppress_output_until
                        )
                        if discard_output and player is not None:
                            await self._stop_process(player)
                            player = None
                            self._current_stream_player = None
                            if self._speaking.is_set() and not self._local_audio_playing.is_set():
                                self._speaking.clear()
                                self._emit(LiveEventType.SPEAKING_ENDED)
                        if server_content and server_content.output_transcription:
                            text = server_content.output_transcription.text or ""
                            if text and not discard_output:
                                self._emit(LiveEventType.OUTPUT_TEXT, text)
                        if message.data and not discard_output:
                            if not self._speaking.is_set():
                                self.logger.info("Gemini Live model audio received; starting playback")
                                self._speaking.set()
                                self._emit(LiveEventType.SPEAKING_STARTED)
                            if player is None or player.returncode is not None:
                                player = await self._start_player(play_target)
                                self._current_stream_player = player
                            assert player.stdin is not None
                            player.stdin.write(message.data)
                            await player.stdin.drain()
                        if server_content and server_content.turn_complete:
                            if player and player.stdin:
                                player.stdin.close()
                                try:
                                    await asyncio.wait_for(player.wait(), timeout=5.0)
                                except asyncio.TimeoutError:
                                    self.logger.warning("pw-play did not exit cleanly; killing")
                                    player.kill()
                                    await player.wait()
                                player = None
                                self._current_stream_player = None
                            self._discard_model_turn.clear()
                            if self._speaking.is_set():
                                self._speaking.clear()
                                self._emit(LiveEventType.SPEAKING_ENDED)
                            break

            tasks = [
                asyncio.create_task(send_mic()),
                asyncio.create_task(send_text_commands()),
                asyncio.create_task(play_audio_files()),
                asyncio.create_task(receive_and_play()),
                asyncio.create_task(self._stop_event.wait()),
            ]
            done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            for task in done:
                if not task.cancelled() and task.exception():
                    raise task.exception()

        await self._stop_process(arecord)
        if player is not None:
            await self._stop_process(player)
        await client.aio.aclose()

    def _resolve_record_device(self) -> str:
        if self.config.record_device != "auto":
            return self.config.record_device
        device = find_first_capture_device()
        if device is None:
            raise RuntimeError("마이크 장치를 자동으로 찾지 못했습니다.")
        self.logger.info("Live microphone: %s", device)
        return device

    def _resolve_play_target(self) -> str | None:
        if self.config.play_target == "none":
            return None
        if self.config.play_target != "auto":
            return self.config.play_target
        target = find_pipewire_playback_target()
        if target is None:
            raise RuntimeError("USB 또는 블루투스 PipeWire 출력 장치를 찾지 못했습니다.")
        self.logger.info("Live speaker target: %s", target)
        return target

    async def _start_arecord(self, device: str) -> asyncio.subprocess.Process:
        process = await asyncio.create_subprocess_exec(
            "arecord",
            "-D",
            device,
            "-f",
            "S16_LE",
            "-r",
            "16000",
            "-c",
            "1",
            "-t",
            "raw",
            "-q",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        if process.stdout is None:
            raise RuntimeError("arecord stdout을 열지 못했습니다.")
        return process

    async def _start_player(self, target: str | None) -> asyncio.subprocess.Process:
        if shutil.which("pw-play") is None:
            raise RuntimeError("pw-play 명령을 찾지 못했습니다.")
        command = ["pw-play", "--rate", "24000", "--channels", "1", "--format", "s16"]
        if target:
            command.extend(["--target", target])
        command.append("-")
        process = await asyncio.create_subprocess_exec(
            *command,
            stdin=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        if process.stdin is None:
            raise RuntimeError("pw-play stdin을 열지 못했습니다.")
        return process

    async def _start_file_player(self, target: str | None, path: str) -> asyncio.subprocess.Process:
        if shutil.which("pw-play") is None:
            raise RuntimeError("pw-play 명령을 찾지 못했습니다.")
        command = ["pw-play"]
        if target:
            command.extend(["--target", target])
        command.append(path)
        return await asyncio.create_subprocess_exec(
            *command,
            stderr=asyncio.subprocess.PIPE,
        )

    def _terminate_current_file_player(self) -> None:
        player = self._current_file_player
        if player is not None and player.returncode is None:
            player.terminate()

    def _terminate_current_stream_player(self) -> None:
        player = self._current_stream_player
        if player is not None and player.returncode is None:
            player.terminate()
        self._current_stream_player = None

    async def _stop_process(self, process: asyncio.subprocess.Process) -> None:
        if process.returncode is not None:
            return
        process.terminate()
        try:
            await asyncio.wait_for(process.wait(), timeout=1.0)
        except asyncio.TimeoutError:
            process.kill()
            await process.wait()
