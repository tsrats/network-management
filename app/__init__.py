import os
import json
from datetime import datetime
from flask import Flask, g, render_template, request#, jsonify#, redirect, session
from app.supabase import user_context_processor, get_devices, get_device, get_device_interfaces, get_interface, get_vlans, get_vlan#, supabase
from app.decorators import login_required, token_required, supa_auth_required
from app.auth import auth
from app.account import account
from app.awx import api_client, get_awx_device #, get_awx_groups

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

@app.route("/devices")
@login_required
@token_required
@supa_auth_required
def devices():
    devices = get_devices()
    return render_template("devices.html", devices=devices)
    
@app.route("/vlans")
@login_required
@token_required
@supa_auth_required
def vlans():
    vlans = get_vlans()
    return render_template("vlans.html", vlans=vlans)

@app.route("/device")
@login_required
@token_required
@supa_auth_required
def device():
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    interfaces = get_device_interfaces(device_id)
    return render_template("device.html", device=device[0], interfaces=interfaces)
    
@app.route("/interface")
@login_required
@token_required
@supa_auth_required
def interface():
    interface_id = request.args.get('id', default='')
    interface = get_interface(interface_id)
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    return render_template("interface.html", device=device[0], interface=interface[0])

@app.route("/device-vlans")
@login_required
@token_required
@supa_auth_required
def device_vlans():
    device_id = request.args.get('device_id', default='')
    vlans = get_vlans(device_id)
    device = get_device(device_id)
    # return(vlans[0]['vlans'])
    return render_template("device-vlans.html", device=device[0], vlans=vlans[0]['vlans'])

@app.route("/vlan")
@login_required
@token_required
@supa_auth_required
def vlan():
    vlan_id = request.args.get('vlan', default='')
    vlan = get_vlan(vlan_id)
    return render_template("vlan.html", vlan=vlan[0])
        
@app.route("/advanced")
@login_required
@token_required
@supa_auth_required
def advanced():
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    client = api_client()
    info = get_awx_device(client, device_id)
    return render_template("advanced.html", device=device[0], info=info)
    #print(groups.results[2].name)
    # nexus = [group for group in groups.results if "nxos9000v" in group.name]
    # return(json.loads(str(nexus)))

# ---------------- Run ----------------
if __name__ == "__main__":
    app.run(debug=True)