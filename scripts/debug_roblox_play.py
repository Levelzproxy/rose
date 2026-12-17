import json
import subprocess
import sys
import time
import urllib.error
import urllib.request

BASE = "http://localhost:8080"


def request(method, url, data=None, timeout=600):
    body = None if data is None else json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("x-access-token", "")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


# 1. create session
status, raw = request("POST", BASE + "/api/sessions", {"game": "roblox"})
print("create session:", status, raw.decode(errors="replace"))
obj = json.loads(raw)
sid = obj["id"]
container = "rose-s-" + sid
print("container:", container)

# 2. play (download + install + launch)
status, raw = request("POST", BASE + "/api/sessions/" + sid + "/play", {"game": "roblox"})
print("play:", status, raw.decode(errors="replace"))

# 3. wait for crash
time.sleep(20)

# 4. connect adb and capture logs
ip = subprocess.check_output(
    ["docker", "inspect", "-f", "{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}", container],
    text=True,
).strip()
print("container ip:", ip)
subprocess.run(["adb", "connect", ip + ":5555"], check=False)
print("=== logcat crash buffer ===")
subprocess.run(["adb", "-s", ip + ":5555", "logcat", "-d", "-b", "crash"], check=False)
print("=== logcat tail (main) ===")
subprocess.run(["adb", "-s", ip + ":5555", "shell", "logcat", "-d", "-t", "120"], check=False)

# cleanup
request("DELETE", BASE + "/api/sessions/" + sid)
print("done")
PY