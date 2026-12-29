"""Start the packaged dashboard and check a real file event in a temporary workspace."""
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def check(command, root):
    data = root / "data"
    data.mkdir()
    watched = root / "fixture.txt"
    watched.write_text("before")
    config = root / "test.yaml"
    config.write_text(json.dumps({"paths": [str(watched)]}), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYHIDS_")}
    env.update(PYHIDS_DATA_DIR=str(data), PYHIDS_CONFIG_PATH=str(config),
               PYHIDS_NO_BROWSER="1", PYTHONIOENCODING="cp1252" if sys.platform == "win32" else "utf-8")
    server = subprocess.Popen(command, cwd=root, env=env)
    log = data / "pyhids.log"
    try:
        deadline = time.monotonic() + 60
        changed = False
        while time.monotonic() < deadline:
            time.sleep(0.4)
            if server.poll() is not None:
                raise RuntimeError(f"Dashboard exited with {server.returncode}")
            if not log.exists():
                continue
            match = re.search(r"Dashboard (http://127\.0\.0\.1:\d+)", log.read_text(encoding="utf-8"))
            if not match:
                continue
            try:
                with urllib.request.urlopen(match[1] + "/api/events?q=fixture.txt", timeout=3) as response:
                    events = json.load(response)
            except urllib.error.URLError:
                continue
            if not changed:
                assert not events
                assert (data / "watchlist.yaml").is_file()
                assert (data / "baseline.json").is_file()
                time.sleep(1)
                watched.write_text("new content")
                changed = True
            elif any(event["payload"].get("change") == "modified" for event in events):
                print("PASS: packaged configuration, baseline, local API, file watcher and search")
                return
        raise TimeoutError("Expected a file change event")
    except Exception:
        if log.exists():
            print(log.read_text(encoding="utf-8")[-3000:])
        raise
    finally:
        if server.poll() is None:
            server.terminate()
        server.wait(timeout=15)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as directory:
        check([str(Path(arg).resolve()) for arg in sys.argv[1:]], Path(directory).resolve())
