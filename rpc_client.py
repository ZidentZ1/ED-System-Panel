from __future__ import annotations

import threading
import time
from typing import Any, Callable

try:
    from pypresence import Presence
except ImportError:
    Presence = None  # type: ignore


class RpcClient:
    """Thread-safe Discord Rich Presence manager with smart instant updates."""

    MIN_INSTANT_COOLDOWN = 5  # seconds between instant activity-change sends

    def __init__(
        self,
        on_status: Callable[[str, bool], None] | None = None,
        on_log: Callable[[str], None] | None = None,
    ) -> None:
        self._on_status = on_status
        self._on_log = on_log
        self._rpc: Any = None
        self._client_id: str = ""
        self._connected: bool = False
        self._running: bool = False
        self._last_sent: float = 0.0
        self._last_activity: str | None = None
        self._last_payload: dict[str, Any] | None = None
        self._lock = threading.Lock()
        self._rpc_lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._pending_payload_fn: Callable[[], tuple[dict[str, Any], int]] | None = None

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def is_running(self) -> bool:
        return self._running

    def _log(self, msg: str) -> None:
        if self._on_log:
            self._on_log(msg)

    def _set_status(self, text: str, connected: bool) -> None:
        self._connected = connected
        if self._on_status:
            self._on_status(text, connected)

    def start(
        self,
        client_id: str,
        payload_fn: Callable[[], tuple[dict[str, Any], int]],
    ) -> None:
        cid = client_id.strip()
        if not cid:
            self._set_status("Missing Client ID", False)
            self._log("Set Discord Client ID in Settings before starting RPC.")
            return
        if Presence is None:
            self._set_status("pypresence missing", False)
            self._log("Library 'pypresence' is not installed. Run pip install -r requirements.txt")
            return

        with self._lock:
            self._client_id = cid
            self._pending_payload_fn = payload_fn
            if self._running:
                return
            self._running = True
            self._stop_event.clear()
            self._last_sent = 0.0
            self._last_activity = None
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()

    def stop(self) -> None:
        with self._lock:
            self._running = False
            self._stop_event.set()
            thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=1.5)
        self._disconnect()
        self._set_status("Stopped", False)
        self._log("Discord RPC stopped.")

    def _connect(self) -> bool:
        if not self._running or self._stop_event.is_set():
            return False
        try:
            rpc = Presence(self._client_id)
            rpc.connect()
            if not self._running or self._stop_event.is_set():
                try:
                    rpc.close()
                except Exception:
                    pass
                return False
            with self._rpc_lock:
                self._rpc = rpc
            self._set_status("Connected", True)
            self._log(f"Connected to Discord (Client ID: {self._client_id}).")
            return True
        except Exception as exc:
            with self._rpc_lock:
                self._rpc = None
            if self._running and not self._stop_event.is_set():
                self._set_status("Disconnected", False)
                self._log(f"Discord connect failed: {exc}")
            return False

    def _disconnect(self) -> None:
        with self._rpc_lock:
            rpc = self._rpc
            self._rpc = None
        if rpc is not None:
            try:
                rpc.clear()
                rpc.close()
            except Exception:
                pass
        self._last_payload = None
        self._last_activity = None

    def _loop(self) -> None:
        while self._running and not self._stop_event.is_set():
            with self._rpc_lock:
                has_rpc = self._rpc is not None
            if not self._connected or not has_rpc:
                if not self._connect():
                    self._stop_event.wait(5)
                    continue

            try:
                if not self._running or self._stop_event.is_set():
                    break
                fn = self._pending_payload_fn
                if not fn:
                    self._stop_event.wait(1)
                    continue
                raw_payload, interval = fn()
                interval = max(15, int(interval))
                now = time.time()
                elapsed = now - self._last_sent
                cur_activity = str(raw_payload.get("_preview", {}).get("activity", ""))

                activity_changed = (
                    self._last_activity is not None
                    and cur_activity != ""
                    and cur_activity != self._last_activity
                )
                should_send = (
                    self._last_sent == 0.0
                    or elapsed >= interval
                    or (activity_changed and elapsed >= self.MIN_INSTANT_COOLDOWN)
                )

                if should_send:
                    send_payload = {
                        k: v for k, v in raw_payload.items() if not k.startswith("_")
                    }
                    if send_payload:
                        with self._rpc_lock:
                            rpc = self._rpc
                            if not self._running or self._stop_event.is_set() or rpc is None:
                                break
                            rpc.update(**send_payload)
                        self._last_payload = send_payload
                        if activity_changed:
                            self._log(f"Instant update -> {cur_activity}")
                    self._last_sent = now
                    self._last_activity = cur_activity
            except Exception as exc:
                if not self._running or self._stop_event.is_set():
                    break
                self._log(f"Discord update error: {exc}")
                self._disconnect()
                self._set_status("Reconnecting...", False)
                self._stop_event.wait(5)
                continue

            self._stop_event.wait(1)
