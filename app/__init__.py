import os
import json
from datetime import datetime
from flask import Flask, g, render_template, request#, jsonify#, redirect, session
from app.supabase import user_context_processor, get_devices, get_device, get_device_interfaces, get_interface#, supabase
from app.decorators import login_required, token_required
from app.auth import auth
from app.account import account
from app.awx import api_client, get_groups 

# ---------------- Configuration ----------------
app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "")
app.context_processor(user_context_processor)
app.register_blueprint(auth)
app.register_blueprint(account)

@app.context_processor
def inject_now():
    return {'now': datetime.utcnow()}
    
@app.teardown_appcontext
def close_supabase(e=None):
    g.pop("supabase", None)

# ---------------- Routes ----------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/denied")
def denied():
    return render_template("unauthorized.html")

@app.route("/dashboard")
@login_required
@token_required
def dashboard():
    devices = get_devices()
    return render_template("dashboard.html", devices=devices)

@app.route("/device")
@login_required
@token_required
def device():
    id = request.args.get('id', default='')
    device = get_device(id)
    interfaces = get_device_interfaces(id)
    return render_template("device.html", device=device[0], interfaces=interfaces)
    
@app.route("/interface")
@login_required
@token_required
def interface():
    id = request.args.get('id', default='')
    interface = get_interface(id)
    device = request.args.get('device', default='')
    device = get_device(device)
    # return(interface[0])
    # interfaces = get_device_interfaces(id)
    return render_template("interface.html", device=device[0], interface=interface[0])

@app.route("/groups")
@login_required
@token_required
def groups():
    client = api_client()
    groups = get_groups(client)
    #print(groups.results[2].name)
    nexus = [group for group in groups.results if "nxos9000v" in group.name]
    return(json.loads(str(nexus)))

# ---------------- Run ----------------
if __name__ == "__main__":
    app.run(debug=True)