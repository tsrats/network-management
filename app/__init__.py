import os
from datetime import datetime
from markupsafe import escape
from flask import Flask, g, render_template, request, redirect, abort#, jsonify#, session
from app.supabase import user_context_processor, get_devices, get_vlans, get_vlan, load_vlans
from app.decorators import login_required, token_required, supa_auth_required
from app.librenms import get_port_by_mac, get_port_by_ip, libre_redirect, get_new_devices_by_group
from app.netbox import nb_client, netbox_redirect, get_all_vlans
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
    site = request.args.get('site', default='')
    if site:
        vlans = get_vlans(site=site)
    else:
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
    
@app.route("/load-vlans", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def run_load_vlans():
    nb = nb_client()
    vlans = get_all_vlans(nb)
    load_vlans(vlans)
    return redirect("/vlans")
    
@app.route("/vlan-on-netbox")
@login_required
@token_required
@supa_auth_required
def vlan_on_netbox():
    netbox_id = request.args.get('netbox_id')
    url = netbox_redirect()
    return redirect(url + "/ipam/vlans/" + netbox_id)

@app.route("/port-search", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def port_search():
    try:
        if request.form.get('IP'):
            IP = request.form.get('IP')
            return redirect("/port-search?IP=" + IP)
        if request.args.get('IP'):
            IP = request.args.get('IP')
            results,mac = get_port_by_ip(escape(IP))
            ip = IP
            if results == 0:
                return render_template("port-search.html", noresult=True)
        if request.form.get('MAC'):
            MAC = request.form.get('MAC')
            return redirect("/port-search?MAC=" + MAC)
        if request.args.get('MAC'):
            MAC = request.args.get('MAC')
            results = get_port_by_mac(escape(MAC))
            mac = MAC
            ip = 0
            if results == 0:
                return render_template("port-search.html", noresult=True)
        return render_template("port-search.html", results=results, mac=mac, ip=ip)
    except NameError:
        return render_template("port-search.html")
    
@app.route("/interface-on-libre")
@login_required
@token_required
@supa_auth_required
def interface_on_libre():
    device_id = request.args.get('device_id')
    port_id = request.args.get('port_id')
    url = libre_redirect()
    return redirect(url + "/device/device=" + device_id + "/tab=port/port=" + port_id + "/")

@app.route("/admin")
@login_required
@token_required
@supa_auth_required
def admin():
    try:
        lazy = request.args.get('lazy_load')
        if lazy:
            return render_template("admin.html")
        new_device = request.args.get('new_device')
        if new_device:
            device_list = get_new_devices_by_group("cisco")
            return render_template("admin.html", devices=device_list)
        return render_template("admin.html")
        abort(400)
    except NameError:
        return render_template("admin.html")

# ---------------- Run ----------------
if __name__ == "__main__":
    app.run(debug=True)