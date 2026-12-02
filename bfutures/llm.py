"""Talk to a model served by Ollama on this computer only (no internet use)."""
import json
import urllib.request

HOST = "http://127.0.0.1:11434"
# Ignore system proxy settings: this traffic must stay on the machine.
_open = urllib.request.build_opener(urllib.request.ProxyHandler({})).open


def local_models(timeout=2):
    try:
        with _open(HOST + "/api/tags", timeout=timeout) as r:
            return [m["name"] for m in json.load(r)["models"]]
    except (OSError, ValueError, KeyError):
        return None


def chat(model, messages, timeout=600):
    body = json.dumps({"model": model, "messages": messages, "stream": False,
                       "options": {"temperature": 0.1, "num_ctx": 4096}}).encode()
    request = urllib.request.Request(HOST + "/api/chat", body, {"Content-Type": "application/json"})
    with _open(request, timeout=timeout) as r:
        reply = json.load(r)
    return reply["message"]["content"].strip(), reply
