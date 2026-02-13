import os
import json
from datetime import datetime
from markupsafe import escape
from flask import Flask, g, session, render_template, request, redirect, jsonify, make_response
from app.supabase import get_pretty_name, get_device, get_pending_status, get_template_by_id, user_context_processor, get_devices, get_vlans, load_vlans, get_audit_log, search_by_interface_description
from app.decorators import login_required, token_required, supa_auth_required
from app.librenms import libre_redirect, get_new_devices_by_group#, get_port_by_mac, get_port_by_ip
from app.netbox import nb_client, netbox_redirect, get_all_vlans
from app.auth import auth, validate_user
from app.account import account
from app.device import device_page
from app.deploy import deploy_page
from app.netdisco import find_node_by_ip, find_node_by_mac

def to_pretty_json(value):
    return json.dumps(value, sort_keys=True,
        indent=4, separators=(',', ': '))

def to_pretty_date(value):
    timestamp = datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%f%z")
    return timestamp.strftime("%B %d, %Y - %H:%M:%S")
    
def to_pretty_name(value):
    return get_pretty_name(value)

def to_device_name(value):
    device = get_device(value)
    return device[0]['name']
    
def to_template_name(value):
    template = get_template_by_id(value)
    return template[0]['name']
    
def get_device_status(value):
    return(get_pending_status(value))
    
def get_device_name(value):
    return(get_device(value)[0]['name'])
    
def to_pretty_admin(value):
  return("Enabled" if value else "Disabled")
    
def to_4x_output(value):
    output = ''
    count = 0
    while count < len(value):
        if count < len(value) - 4:
            output = output + f"{value[count]} - {value[count+1]} - {value[count+2]} - {value[count+3]}\n"
            count = count + 4
        else:
            remainder = len(value) - count
            if remainder == 3:
                output = output + f"{value[count]} - {value[count+1]} - {value[count+2]}"
            elif remainder == 2:
                output = output + f"{value[count]} - {value[count+1]}"
            else:
                output = output + f"{value[count]}"
            count = count + remainder
    return output
# ---------------- Configuration ----------------
app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "")
session_permanent = os.environ.get("SESSION_PERMANENT", False)
app.config["SESSION_PERMANENT"] = session_permanent
app.context_processor(user_context_processor)
app.register_blueprint(auth)
app.register_blueprint(account)
app.register_blueprint(device_page)
app.register_blueprint(deploy_page)
app.jinja_env.filters['tojson_pretty'] = to_pretty_json
app.jinja_env.filters['todate_pretty'] = to_pretty_date
app.jinja_env.filters['toname_pretty'] = to_pretty_name
app.jinja_env.filters['toadmin_pretty'] = to_pretty_admin
app.jinja_env.filters['todevice_name'] = to_device_name
app.jinja_env.filters['totemplate_name'] = to_template_name
app.jinja_env.filters['getdevice_status'] = get_device_status
app.jinja_env.filters['getdevice_name'] = get_device_name
app.jinja_env.filters['to4x_output'] = to_4x_output

@app.context_processor
def inject_now():
    return {'now': datetime.utcnow()}
    
@app.teardown_appcontext
def close_supabase(e=None):
    g.pop("supabase", None)

# ---------------- Routes ----------------
@app.route("/")
def index():
    """
    Base URL, simple index to other routes.
    """
    return render_template("index.html")

@app.route("/health")
def health():
    return("OK")

@app.route("/denied")
def denied():
    """
    Page displayed when SSO fails (i.e. not in proper group)
    """
    return render_template("unauthorized.html")

@app.route("/docs")
@login_required
def docs():
    """
    Link to these docs.
    """
    url = os.environ.get("DOCS_URL", "")
    return redirect(url)
    
@app.route("/api/<path:subpath>")
@login_required
def api(subpath):
    """
    Call given path with the API flag set
    """
    if request.args:
        args = ""
        for k,v in request.args.items():
            args = args + k + "=" + v + "&"
        return redirect(f"/{escape(subpath)}?api=1&{args}")
    else:
        return redirect(f"/{escape(subpath)}?api=1")

@app.route("/devices")
@login_required
@token_required
@supa_auth_required
def devices():
    """
    Top level page to show all devices in database.
    """
    api = request.args.get('api', default=0)
    devices = get_devices()
    if api:
      response_data = {
          "devices": devices
      }
      return make_response(jsonify(response_data), 200)
    else:
      return render_template("devices.html", devices=devices)   

@app.route("/vlans")
@login_required
@token_required
@supa_auth_required
def vlans():
    """
    Top level page to show all VLANs in database. Allows syncing
    VLANs with Netbox.
    """
    api = request.args.get('api', default=0)
    site = request.args.get('site', default='')
    if site:
        vlans = get_vlans(site=site)
    else:
        vlans = get_vlans()
    if api:
        response_data = {
            "vlans": vlans
        }
        return make_response(jsonify(response_data), 200)
    else:
      return render_template("vlans.html", vlans=vlans)
    
@app.route("/load-vlans", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def run_load_vlans():
    """
    Syncs VLANs with Netbox.
    """
    nb = nb_client()
    vlans = get_all_vlans(nb)
    load_vlans(vlans)
    return redirect("/vlans")
    
@app.route("/vlan-on-netbox")
@login_required
@token_required
@supa_auth_required
def vlan_on_netbox():
    """
    Redirects to VLAN page on Netbox.
    """
    netbox_id = request.args.get('netbox_id')
    url = netbox_redirect()
    return redirect(url + "/ipam/vlans/" + netbox_id)
    
@app.route("/port-query", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def port_query():
    """
    Allows for searching the DB for a port description
    and then configuring or showing the status of all 
    ports that match across all devices.
    """
    api = request.args.get('api', default=0)
    try:
        if request.form.get('pq'):
            portQuery = request.form.get('pq')
            response = search_by_interface_description(portQuery)
            if api:
                response_data = {
                    "search": portQuery,
                    "results": response
                }
                return make_response(jsonify(response_data), 200)
            else:
              return render_template("port-query.html", search=portQuery, results=response)
        else:
            return render_template("index.html")
    except NameError:
        return render_template("index.html")

@app.route("/port-search", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def port_search():
    """
    Allows for searching LibreNMS FDB for location
    of devices on the network by IP or MAC.
    """
    try:
        if request.form.get('IP'):
            ip = request.form.get('IP')
            return redirect("/port-search?IP=" + ip)
        if request.args.get('IP'):
            ip = request.args.get('IP')
            device,port,mac,router = find_node_by_ip(escape(ip))
            if device == 0:
                return render_template("port-search.html", noresult=True)
        if request.form.get('MAC'):
            mac = request.form.get('MAC')
            return redirect("/port-search?MAC=" + mac)
        if request.args.get('MAC'):
            mac = request.args.get('MAC')
            device,port,ip,router = find_node_by_mac(escape(mac))
            if device == 0:
                return render_template("port-search.html", noresult=True)
        return render_template("port-search.html", mac=mac, ip=ip, switch=device, port=port, router=router)
    except NameError:
        return render_template("port-search.html")
    
@app.route("/interface-on-libre")
@login_required
@token_required
@supa_auth_required
def interface_on_libre():
    """
    Redirects to Device page on LibreNMS in FDB.
    """
    device_id = request.args.get('device_id')
    port_id = request.args.get('port_id')
    url = libre_redirect()
    return redirect(url + "/device/device=" + device_id + "/tab=port/port=" + port_id + "/")

@app.route("/admin", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def admin():
    """
    Catchall page for advanced features of the entire app.
    """
    try:
        lazy = request.args.get('lazy_load')
        if lazy:
            return render_template("admin.html")
        new_device = request.args.get('new_device')
        audit = request.args.get('audit')
        if audit:
            id = request.args.get('id')
            if id:
                audit = get_audit_log(id)
                return render_template("audit_log.html", audit=audit[0], id=id)
            audit = get_audit_log()
            return render_template("audit_log.html", audit=audit)
        if new_device:
            device_list = get_new_devices_by_group("cisco")
            return render_template("admin.html", devices=device_list)
        delete_device = request.args.get('delete_device')
        if delete_device:
            admin_groups = os.environ.get("ADMIN_GROUPS", "")
            allowed = validate_user(admin_groups)
            if allowed:
                devices = get_devices()
                return render_template("admin.html", current_devices=devices)
            else:
                return render_template("403.html")
        if "response" in session:
            response_dict = session['response']
            if response_dict:
                interfaces = []
                vlans = []
                for item in response_dict:
                    if "ifName" in item:
                        interfaces.append(item)
                    elif "vlan_id" in item:
                        vlans.append(item)
                    else:
                        deleted_device=item
                return render_template("deleted-device.html", interfaces=interfaces, vlans=vlans, deleted_device=deleted_device)
        return render_template("admin.html")
    except NameError:
        return render_template("admin.html")

@app.errorhandler(404)
def not_found(e):
    return render_template("404.html")

# ---------------- Run ----------------
if __name__ == "__main__":
    app.run(debug=True)