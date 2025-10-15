import os
from datetime import datetime
from markupsafe import escape
from flask import Flask, g, render_template, request#, jsonify#, redirect, session
from app.supabase import user_context_processor, get_devices, get_vlans, get_vlan#, supabase
from app.decorators import login_required, token_required, supa_auth_required
from app.librenms import get_port_by_mac, get_port_by_ip
from app.auth import auth
from app.account import account
from app.device import device_page

# ---------------- Configuration ----------------
app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "")
app.context_processor(user_context_processor)
app.register_blueprint(auth)
app.register_blueprint(account)
app.register_blueprint(device_page)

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

@app.route("/vlan")
@login_required
@token_required
@supa_auth_required
def vlan():
    vlan_id = request.args.get('vlan', default='')
    vlan = get_vlan(vlan_id)
    return render_template("vlan.html", vlan=vlan[0])

@app.route("/port-search", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def port_search():
    if request.method == "POST":
        try:
            if request.form.get('IP'):
                IP = request.form.get('IP')
                results = get_port_by_ip(escape(IP))
                if results == 0:
                    return render_template("port-search.html", noresult=True)
            if request.form.get('MAC'):
                MAC = request.form.get('MAC')
                results = get_port_by_mac(escape(MAC))
                if results == 0:
                    return render_template("port-search.html", noresult=True)
            return render_template("port-search.html", results=results)
        except NameError:
            return render_template("port-search.html", noresult=True)
    else:
        return render_template("port-search.html")

# ---------------- Run ----------------
if __name__ == "__main__":
    app.run(debug=True)