import json, time, urllib.request, os

URL = "http://127.0.0.1:8080/active_users"
USAGE_LOG = "usage.log"
EVENTS_LOG = "events.log"
M = {"all": "All courses", "js": "JavaScript", "python": "Python", "spx": "Financial literacy"}
LABEL = {
    "JOINED": "🟢 JOINED",
    "LEFT": "⚪ LEFT",
    "SOLVING": "⚙️ SOLVING",
    "WRONG_CREDS": "❌ WRONG LOGIN",
    "STOPPED_BY_USER": "⏹ USER STOPPED",
    "ERROR": "⚠️ ERROR",
    "DONE": "🏁 DONE",
}

for fn in (USAGE_LOG, EVENTS_LOG):
    open(fn, "a").close()

fu = open(USAGE_LOG, encoding="utf-8"); fu.seek(0, 2)
fe = open(EVENTS_LOG, encoding="utf-8"); fe.seek(0, 2)

nums = {}            # cid -> #number
history = {}         # cid -> {"ip":.., "events":[(time,label)]}

def num(cid):
    if cid not in nums:
        nums[cid] = len(nums) + 1
    return nums[cid]

def ensure(cid, ip):
    if cid not in history:
        history[cid] = {"ip": ip, "events": []}
    if ip != "-":
        history[cid]["ip"] = ip
    return history[cid]

def add(cid, ip, t, label):
    h = ensure(cid, ip)
    h["events"].append((t, label))

def render(down):
    os.system("clear")
    print("Monitoring... (Ctrl+C to exit)   updated", time.strftime("%H:%M:%S"))
    if down:
        print("⚠️ Server is down")
    print("=" * 60)
    for cid in sorted(history, key=num):
        h = history[cid]
        print(f"#{num(cid)}  {h['ip']} | {cid}")
        for t, label in h["events"]:
            print(f"     {t}  {label}")
        print("-" * 60)

prev = set()
down = False
while True:
    t = time.strftime("%H:%M:%S")
    try:
        d = json.load(urllib.request.urlopen(URL, timeout=3))
        down = False
        cur = set(d["users"])
        for u in sorted(cur - prev):
            ip, cid = u.split(" | ")
            if cid != "-":
                add(cid, ip, t, LABEL["JOINED"])
        for u in sorted(prev - cur):
            ip, cid = u.split(" | ")
            if cid != "-":
                add(cid, ip, t, LABEL["LEFT"])
        prev = cur
    except Exception:
        down = True

    for line in fu.read().splitlines():
        p = [x.strip() for x in line.split("|")]
        if len(p) >= 4:
            tt, ip, cid, mode = p[0][11:], p[1], p[2], p[3]
            add(cid, ip, tt, f"▶ START → {M.get(mode, mode)}")

    for line in fe.read().splitlines():
        p = [x.strip() for x in line.split("|")]
        if len(p) >= 3:
            tt, tag, cid = p[0], p[1], p[2]
            add(cid, "-", tt, LABEL.get(tag, tag))

    render(down)
    time.sleep(1)
