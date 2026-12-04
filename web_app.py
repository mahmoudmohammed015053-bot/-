import os, re, sys, threading
from flask import Flask, send_file, request, jsonify
import importlib.util
from ar_translator import translate_log
import time as _t

# تغيير مسار العمل لمجلد المشروع لضمان قراءة وكتابة اللوج والملفات بدقة
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

spec = importlib.util.spec_from_file_location("solver", os.path.join(BASE_DIR, "اخر كود غير مختبر.py"))
solver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(solver)

app = Flask(__name__)

# ==========================================
# غير هذه القيمة إلى True لقفل الموقع، وإلى False لفتحه
MAINTENANCE_MODE = False
# ==========================================

_seen = {}

@app.before_request
def _before():
    # التحقق من وضع الصيانة أولاً
    if MAINTENANCE_MODE:
        offline_path = os.path.join(BASE_DIR, "offline.html")
        if os.path.exists(offline_path):
            with open(offline_path, encoding="utf-8") as f:
                return f.read(), 503
        return "<h1>الموقع تحت الصيانة حالياً</h1>", 503

    # تسجيل نشاط الزوار (يدعم PythonAnywhere و Cloudflare)
    ip = request.headers.get("X-Real-IP") or request.headers.get("CF-Connecting-IP") or request.remote_addr or "local"
    _seen[ip + " | " + request.args.get("cid", "-")] = _t.time()

@app.route("/active_users")
def _active():
    # تم تأمين الصفحة بكلمة سر حتى لا يراها الزوار، افتحها عبر: /active_users?key=mahmoud2026
    if request.args.get("key") != "mahmoud2026":
        return "forbidden", 403
    now = _t.time()
    act = {k: int(now - t) for k, t in _seen.items() if now - t < 10}
    return jsonify({"count": len(act), "users": act, "solving": [c for c, s in sessions.items() if s["running"]], "results": {c: s["result"] for c, s in sessions.items() if "result" in s and not s["running"]}})

sessions = {}
_tl = threading.local()
ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')

def get_s():
    cid = (request.args.get("cid") or "-")[:32]
    if cid not in sessions:
        sessions[cid] = {"logs": [], "running": False, "stop": False}
    return sessions[cid]

class Router:
    def __init__(self, orig):
        self.orig = orig
    def write(self, msg):
        st = getattr(_tl, "st", None)
        if st is None:
            return self.orig.write(msg)
        if st["stop"]:
            raise KeyboardInterrupt("Stopped by user")
        t = translate_log(ansi_escape.sub('', msg))
        if t:
            st["logs"].append(t)
    def flush(self):
        pass

sys.stdout = Router(sys.stdout)

def run_task(st, sid, pw, mode, cid):
    _tl.st = st
    _tl.cid = cid
    logs = st["logs"]
    try:
        logs.append("⏳ جاري تسجيل الدخول وفحص الحساب...")
        s, userinfo = solver.login(sid, pw)
        logs.append(f"✅ تم تسجيل الدخول بنجاح! كود الطالب: {userinfo.get('login_id', sid)}")
        _, _, _, courses, _ = solver.detect_account_info(userinfo)

        if mode == "all":
            for c in courses:
                solver.run_course(s, c, 0)
            solver.run_spx_all(sid, pw, 1)
        elif mode == "js":
            js = [c for c in courses if "javascript" in (c.get("course_code") or c.get("content_id") or "").lower()]
            if not js:
                logs.append("⚠️ مادة JavaScript غير متاحة في هذا الحساب.")
            for c in js:
                solver.run_course(s, c, 0)
        elif mode == "python":
            py = [c for c in courses if "python" in (c.get("course_code") or c.get("content_id") or "").lower()]
            if not py:
                logs.append("⚠️ مادة Python غير متاحة في هذا الحساب.")
            for c in py:
                solver.run_course(s, c, 0)
        elif mode == "spx":
            solver.run_spx_all(sid, pw, 1)

        logs.append("🎉 خلصنا وبعدين روح ذاكر يا فاشل 😂📚")
    except KeyboardInterrupt:
        logs.append("⏹ تم إيقاف التشغيل بناءً على طلبك.")
    except Exception as e:
        msg = str(e).lower()
        if any(k in msg for k in ("login", "password", "401", "403", "account info")):
            logs.append("❌ بيناتك غلط يمعلم/ه روح صححها وجرب تاني")
        else:
            logs.append(f"⚠️ حدث خطأ: {e}")
    finally:
        last = logs[-1] if logs else ""
        if "بيناتك غلط" in last:
            st["result"] = "wrong_creds"
        elif "تم إيقاف" in last:
            st["result"] = "stopped_by_user"
        elif "حدث خطأ" in last:
            st["result"] = "error"
        else:
            st["result"] = "done"
        st["running"] = False
        st["stop"] = False
        cid = getattr(_tl, "cid", "-")
        open("events.log", "a", encoding="utf-8").write(_t.strftime("%H:%M:%S") + " | " + st["result"].upper() + " | " + cid + "\n")
        _tl.st = None

@app.route('/profile.jpg')
def profile():
    return send_file('profile.jpg')

@app.route('/')
def index():
    return send_file('index.html')

@app.route('/start', methods=['POST'])
def start():
    st = get_s()
    if st["running"]:
        return jsonify({"status": "already running"})
    data = request.json
    ip = request.headers.get("X-Real-IP") or request.headers.get("CF-Connecting-IP") or request.remote_addr or "local"
    open("usage.log", "a", encoding="utf-8").write(_t.strftime("%Y-%m-%d %H:%M:%S") + " | " + ip + " | " + (request.args.get("cid") or "-") + " | " + str(data.get("mode")) + "\n")
    st["logs"] = []
    st["stop"] = False
    st["running"] = True
    open("events.log", "a", encoding="utf-8").write(_t.strftime("%H:%M:%S") + " | SOLVING | " + (request.args.get("cid") or "-") + "\n")
    threading.Thread(target=run_task, args=(st, data['sid'], data['pw'], data['mode'], request.args.get('cid') or '-'), daemon=True).start()
    return jsonify({"status": "started"})

@app.route('/stop', methods=['POST'])
def stop():
    get_s()["stop"] = True
    return jsonify({"status": "stopping"})

@app.route('/clear', methods=['POST'])
def clear():
    get_s()["logs"] = []
    return jsonify({"status": "cleared"})

@app.route('/logs')
def get_logs():
    st = get_s()
    return jsonify({"logs": st["logs"], "running": st["running"]})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8080))
    print(f"Open in Chrome: http://127.0.0.1:{port}")
    app.run(host='0.0.0.0', port=port, threaded=True)
