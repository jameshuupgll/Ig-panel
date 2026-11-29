from flask import Flask, render_template, request, redirect, url_for, session, jsonify
from datetime import datetime
import automation

app = Flask(__name__)
app.secret_key = "james-xyz-change-me"
PASSWORD = "jamesabbu"
state = {"log": []}
auto = None


def log(msg):
    ts = datetime.now().strftime("%H:%M:%S")
    state["log"].append(f"[{ts}] {msg}")
    state["log"] = state["log"][-300:]
    print(f"[{ts}] {msg}")


def get_auto():
    global auto
    if auto is None:
        auto = automation.IGAutomation(log)
    return auto


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password", "") == PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("panel"))
        return render_template("login.html", error="❌ Wrong password")
    return render_template("login.html")


@app.route("/panel")
def panel():
    if not session.get("logged_in"):
        return redirect(url_for("login"))
    return render_template("panel.html")


@app.route("/api/ig-login", methods=["POST"])
def ig_login():
    if not session.get("logged_in"):
        return jsonify({"ok": False})
    d = request.json
    ok = get_auto().login(d.get("username", ""), d.get("password", ""))
    return jsonify({"ok": ok, "msg": "✅ IG login done" if ok else "❌ Login fail"})


@app.route("/api/save-state", methods=["POST"])
def save_state():
    if not session.get("logged_in"):
        return jsonify({"ok": False})
    d = request.json
    ok = get_auto().save_state_json(d.get("state", ""))
    return jsonify({"ok": ok, "msg": "✅ Saved" if ok else "❌ Invalid JSON"})


@app.route("/api/attack/start", methods=["POST"])
def attack_start():
    if not session.get("logged_in"):
        return jsonify({"ok": False})
    d = request.json
    a = get_auto()
    if not a.has_session():
        return jsonify({"ok": False, "msg": "पहले IG login करो"})

    url = d.get("url", "").strip()
    template = d.get("template", "")
    delay = float(d.get("delay", 0.24))

    if not url:
        return jsonify({"ok": False, "msg": "Group URL डालो"})
    if not template or not template.strip():
        return jsonify({"ok": False, "msg": "Message खाली है"})
    if "{target}" in template:
        return jsonify({
            "ok": False,
            "msg": "Attack में {target} नहीं — वो सिर्फ Name Changer के लिए है"
        })

    a.start_attack(url, template, delay)
    return jsonify({"ok": True, "msg": f"🔥 Attack started @ {delay}s"})


@app.route("/api/namechange/start", methods=["POST"])
def namechange_start():
    if not session.get("logged_in"):
        return jsonify({"ok": False})
    d = request.json
    a = get_auto()
    if not a.has_session():
        return jsonify({"ok": False, "msg": "पहले IG login करो"})

    url = d.get("url", "").strip()
    template = d.get("template", "")
    target = d.get("target", "").strip()
    interval = int(d.get("interval", 600))

    if not url:
        return jsonify({"ok": False, "msg": "Group URL डालो"})
    if not template or not template.strip():
        return jsonify({"ok": False, "msg": "Template खाली है"})
    if "{target}" in template and not target:
        return jsonify({"ok": False, "msg": "Template में {target} है — Target Name भरो"})

    a.start_namechange(url, template, target, interval)
    return jsonify({"ok": True, "msg": f"🔥 Name changer @ {interval}s"})


@app.route("/api/stop", methods=["POST"])
def stop():
    if not session.get("logged_in"):
        return jsonify({"ok": False})
    get_auto().stop_all()
    log("🛑 All stopped")
    return jsonify({"ok": True, "msg": "🛑 Stopped"})


@app.route("/api/status")
def status():
    if not session.get("logged_in"):
        return jsonify({"ok": False})
    a = get_auto()
    return jsonify({
        "ok": True, "has_session": a.has_session(),
        "attack": a.attack_running, "namechange": a.namechange_running,
        "log": state["log"][-40:],
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False, threaded=True)
