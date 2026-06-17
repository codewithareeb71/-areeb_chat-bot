import json
import logging
import requests
from typing import Optional, List, Dict, Any, Generator
from datetime import datetime, timedelta
from database.database import DatabaseManager
from PyQt6.QtCore import QObject, pyqtSignal, QTimer

logger = logging.getLogger(__name__)

OLLAMA_BASE_URL = "http://localhost:11434"
POLL_INTERVAL_MS = 5000
REQUEST_TIMEOUT = 10
STREAM_TIMEOUT = (10, 300)


class OllamaConnection(QObject):
    status_changed = pyqtSignal(str)
    models_updated = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._status = "checking"
        self._models: List[Dict[str, Any]] = []
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._poll)
        self._timer.start(POLL_INTERVAL_MS)
        self._poll()

    @property
    def status(self) -> str:
        return self._status

    @property
    def models(self) -> List[Dict[str, Any]]:
        return self._models

    def _poll(self):
        old_status = self._status
        try:
            resp = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=REQUEST_TIMEOUT)
            if resp.status_code == 200:
                self._status = "connected"
                data = resp.json()
                models = [
                    {
                        "name": m["name"],
                        "size": m.get("size", 0),
                        "modified_at": m.get("modified_at", ""),
                    }
                    for m in data.get("models", [])
                ]
                self._models = models
                self.models_updated.emit(models)
            else:
                self._status = "error"
        except requests.ConnectionError:
            self._status = "disconnected"
        except requests.Timeout:
            self._status = "timeout"
        except Exception as e:
            logger.debug(f"Ollama poll error: {e}")
            self._status = "error"

        if self._status != old_status:
            self.status_changed.emit(self._status)

    def check_now(self):
        self._poll()

    def stop(self):
        self._timer.stop()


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
