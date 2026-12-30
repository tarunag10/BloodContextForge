"""Bounded stdio event bridge to the explicitly configured Blood watcher."""
import os
import selectors
import subprocess
import time
from pathlib import Path


class WatchError(RuntimeError):
    pass


class NativeWatcher:
    def __init__(self, executable, root):
        self.executable = Path(executable).expanduser()
        if not self.executable.is_absolute():
            raise WatchError("Native watcher must be an absolute executable path.")
        self.root = str(root)
        self.proc = None
        self.selector = None
        self.buffer = b""

    def start(self):
        self.close()
        try:
            self.proc = subprocess.Popen([str(self.executable), self.root], stdout=subprocess.PIPE,
                                         stderr=subprocess.DEVNULL, bufsize=0)
            self.selector = selectors.DefaultSelector()
            self.selector.register(self.proc.stdout, selectors.EVENT_READ)
            self.buffer = b""
            if self.read(15) != "ready":
                raise WatchError("Native watcher did not attach.")
        except (OSError, ValueError, WatchError) as exc:
            self.close()
            raise WatchError("Configured Blood watcher failed to start.") from exc

    def read(self, timeout):
        deadline = time.monotonic() + timeout
        while True:
            if b"\n" in self.buffer:
                line, self.buffer = self.buffer.split(b"\n", 1)
                if line not in {b"ready", b"refresh", b"overflow"}:
                    raise WatchError("Unexpected native watcher signal.")
                return line.decode("ascii")
            remaining = deadline - time.monotonic()
            if remaining <= 0 or not self.selector.select(remaining):
                return None
            chunk = os.read(self.proc.stdout.fileno(), 4096)
            if not chunk:
                raise WatchError("Native watcher exited unexpectedly.")
            self.buffer += chunk
            if len(self.buffer) > 8192:
                raise WatchError("Native watcher output exceeded limit.")

    def close(self):
        if self.selector is not None:
            self.selector.close()
            self.selector = None
        if self.proc is not None:
            if self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait()
            if self.proc.stdout is not None:
                self.proc.stdout.close()
            self.proc = None
