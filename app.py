from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import automation, os, time, uuid

app = Flask(__name__)
app.secret_key = "james-xyz-change-me"
PASSWORD = "jamesabbu"

tasks = {}
main_state_path = "ig_state.json"

def log_to_task(task_id, msg):
    if task_id in tasks:
        tasks[task_id]["logs"].append(msg)
        if len(tasks[task_id]["logs"]) > 50:
            tasks[task_id]["logs"] = tasks[task_id]["logs"][-50:]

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
    if not session.get("logged_in"): return redirect(url_for("login"))
    return render_template("panel.html")

@app.route("/api/save-id", methods=["POST"])
def save_id():
    if not session.get("logged_in"): return jsonify({"ok": False})
    sid = request.json.get("sessionid", "").strip()
    if not sid: return jsonify({"ok": False, "msg": "❌ Session ID खाली है!"})
    
    temp_auto = automation.IGAutomation(lambda x,y:None, main_state_path, "Main")
    ok, msg = temp_auto.save_sessionid(sid)
    if ok:
        return jsonify({"ok": True, "msg": "✅ Session ID Saved!"})
    return jsonify({"ok": False, "msg": f"❌ {msg}"})

@app.route("/api/add-task", methods=["POST"])
def add_task():
    if not session.get("logged_in"): return jsonify({"ok": False})
    if not os.path.exists(main_state_path):
        return jsonify({"ok": False, "msg": "पहले Session ID सेव करें!"})
        
    url = request.json.get("url", "").strip()
    if not url: return jsonify({"ok": False, "msg": "❌ Group URL खाली है!"})

    task_id = str(uuid.uuid4())[:6]
    auto = automation.IGAutomation(lambda tid, m: log_to_task(tid, m), main_state_path, task_id)
    tasks[task_id] = {
        "id": task_id,
        "url": url,
        "auto": auto,
        "logs": [f"[{time.strftime('%H:%M:%S')}] ✅ Task Created"]
    }
    return jsonify({"ok": True, "msg": "Task Added!"})

@app.route("/api/tasks")
def get_tasks():
    if not session.get("logged_in"): return jsonify({"ok": False})
    res = []
    for tid, data in tasks.items():
        a = data["auto"]
        res.append({
            "id": tid,
            "url": data["url"],
            "attack": a.attack_running,
            "namechange": a.namechange_running,
            "logs": data["logs"][-15:]
        })
    return jsonify({"ok": True, "tasks": res})

@app.route("/api/task/<tid>/start-attack", methods=["POST"])
def start_task_attack(tid):
    if not session.get("logged_in") or tid not in tasks: return jsonify({"ok": False})
    target = request.json.get("target", "").strip()
    if not target: return jsonify({"ok": False, "msg": "Target Name खाली है!"})
    
    # 👇 आपका दिया हुआ लंबा टेक्स्ट
    template = (
        "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
        "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
        "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
        "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
        "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
        "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
        "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
        "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
        "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>\n\n\n\n"
        "⟨ {target} ⟩  ✩‧₊ 𝐓ᴇʀɪ 𝐌ᴀᴀ 𝐊ɪ 𝐂ʜᴜᴛ 𝐒ɪʟᴀʏɪ 𝐊ʀ ˖ ᡣ𐭩 ⊹ <{emoji}>"
    )
    
    tasks[tid]["auto"].start_attack(tasks[tid]["url"], template, target)
    log_to_task(tid, f"[{time.strftime('%H:%M:%S')}] 🔥 Attack Started")
    return jsonify({"ok": True, "msg": "Attack Started!"})

@app.route("/api/task/<tid>/start-name", methods=["POST"])
def start_task_name(tid):
    if not session.get("logged_in") or tid not in tasks: return jsonify({"ok": False})
    target = request.json.get("target", "").strip()
    if not target: return jsonify({"ok": False, "msg": "Target Name खाली है!"})
    
    template = "{target} say James abbu {heart}"
    tasks[tid]["auto"].start_namechange(tasks[tid]["url"], template, target)
    log_to_task(tid, f"[{time.strftime('%H:%M:%S')}] ✏️ Name Changer Started")
    return jsonify({"ok": True, "msg": "Name Changer Started!"})

@app.route("/api/task/<tid>/stop", methods=["POST"])
def stop_task(tid):
    if not session.get("logged_in") or tid not in tasks: return jsonify({"ok": False})
    tasks[tid]["auto"].stop_all()
    log_to_task(tid, f"[{time.strftime('%H:%M:%S')}] 🛑 Stopped")
    return jsonify({"ok": True, "msg": "Stopped!"})

@app.route("/api/task/<tid>/delete", methods=["POST"])
def delete_task(tid):
    if not session.get("logged_in") or tid not in tasks: return jsonify({"ok": False})
    tasks[tid]["auto"].stop_all()
    del tasks[tid]
    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=80, debug=False, threaded=True)
