import json
import logging
import requests
from typing import Optional, List, Dict, Any, Generator
from datetime import datetime, timedelta
from database.database import DatabaseManager
from PyQt6.QtCore import QObject, pyqtSignal, QThread, QTimer

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = "http://localhost:11434"
POLL_INTERVAL_MS = 5000
REQUEST_TIMEOUT = 3
STREAM_TIMEOUT = (5, 300)


class PollWorker(QObject):
    status_changed = pyqtSignal(str)
    models_updated = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._running = True
        self._last_status = "checking"

    def stop(self):
        self._running = False

    def poll_once(self):
        if not self._running:
            return
        try:
            resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=3)
            if resp.status_code == 200:
                status = "connected"
                data = resp.json()
                models = [
                    {
                        "name": m["name"],
                        "size": m.get("size", 0),
                        "modified_at": m.get("modified_at", ""),
                    }
                    for m in data.get("models", [])
                ]
                self.models_updated.emit(models)
            else:
                status = "error"
                models = []
        except requests.ConnectionError:
            status = "disconnected"
            models = []
        except requests.Timeout:
            status = "timeout"
            models = []
        except Exception as e:
            logger.debug(f"Ollama poll error: {e}")
            status = "error"
            models = []

        if status != self._last_status:
            self._last_status = status
            self.status_changed.emit(status)

        if status != "connected":
            self.models_updated.emit(models)


class PollThread(QThread):
    def __init__(self, worker: PollWorker, parent=None):
        super().__init__(parent)
        self.worker = worker

    def run(self):
        import time
        while self.worker._running:
            self.worker.poll_once()
            for _ in range(POLL_INTERVAL_MS // 100):
                if not self.worker._running:
                    return
                time.sleep(0.1)

    def stop(self):
        self.worker.stop()
        self.wait(3000)


class OllamaConnection(QObject):
    status_changed = pyqtSignal(str)
    models_updated = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._status = "checking"
        self._models: List[Dict[str, Any]] = []
        self._worker = PollWorker()
        self._worker.status_changed.connect(self._on_status)
        self._worker.models_updated.connect(self._on_models)
        self._thread = PollThread(self._worker, self)
        self._thread.start()

    def _on_status(self, status: str):
        if status != self._status:
            self._status = status
            self.status_changed.emit(status)

    def _on_models(self, models: list):
        self._models = models
        if models:
            self.models_updated.emit(models)

    @property
    def status(self) -> str:
        return self._status

    @property
    def models(self) -> List[Dict[str, Any]]:
        return self._models

    def check_now(self):
        self._worker.poll_once()

    def stop(self):
        self._thread.stop()

    def __del__(self):
        self.stop()


class OllamaClient:
    def __init__(self):
        self.base_url = OLLAMA_BASE_URL
        self.db = DatabaseManager()

    def is_running(self) -> bool:
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=REQUEST_TIMEOUT)
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def list_models(self) -> List[Dict[str, Any]]:
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=REQUEST_TIMEOUT)
            if resp.status_code == 200:
                return resp.json().get("models", [])
        except requests.RequestException as e:
            logger.warning(f"Failed to list models: {e}")
        return []

    def check_model(self, model_name: str) -> bool:
        try:
            resp = requests.post(
                f"{self.base_url}/api/generate",
                json={"model": model_name, "prompt": "", "stream": False},
                timeout=REQUEST_TIMEOUT,
            )
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def generate_stream(
        self,
        model: str,
        messages: List[Dict[str, str]],
    ) -> Generator[str, None, None]:
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "options": {"temperature": 0.7, "top_p": 0.9},
        }

        try:
            resp = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=STREAM_TIMEOUT,
                stream=True,
            )
            resp.raise_for_status()

            for line in resp.iter_lines(decode_unicode=True):
                if not line:
                    continue
                try:
                    data = json.loads(line)
                except json.JSONDecodeError:
                    continue

                if "error" in data:
                    yield f"Error: {data['error']}"
                    return

                msg = data.get("message", {})
                content = msg.get("content", "")
                if content:
                    yield content

                if data.get("done", False):
                    return

        except requests.ConnectionError:
            yield "Error: Cannot connect to Ollama. Make sure it is running with `ollama serve`."
        except requests.Timeout:
            yield "Error: Connection timed out. The model may still be loading."
        except requests.RequestException as e:
            yield f"Error: {str(e)}"

    def pull_model(self, model_name: str) -> Generator[Dict[str, Any], None, None]:
        try:
            resp = requests.post(
                f"{self.base_url}/api/pull",
                json={"name": model_name, "stream": True},
                timeout=None,
                stream=True,
            )
            resp.raise_for_status()
            for line in resp.iter_lines(decode_unicode=True):
                if line:
                    try:
                        yield json.loads(line)
                    except json.JSONDecodeError:
                        continue
        except requests.RequestException as e:
            yield {"error": str(e)}

    def delete_model(self, model_name: str) -> bool:
        try:
            resp = requests.delete(
                f"{self.base_url}/api/delete",
                json={"name": model_name},
                timeout=REQUEST_TIMEOUT,
            )
            return resp.status_code == 200
        except requests.RequestException:
            return False
