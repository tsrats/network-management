from flask import Blueprint, render_template, request, url_for, redirect
from app.supabase import user_context_processor, get_device, get_device_interfaces, get_interface, get_vlans
from app.decorators import login_required, token_required, supa_auth_required
from app.awx import api_client, get_awx_device
from app.librenms import update_device_interfaces

device_page = Blueprint("device", __name__, url_prefix="/device")
device_page.context_processor(user_context_processor)

@device_page.route("/")
@login_required
@token_required
@supa_auth_required
def device():
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    return render_template("device/index.html", device=device[0])

@device_page.route("/interfaces")
@login_required
@token_required
@supa_auth_required
def interfaces():
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    interfaces = get_device_interfaces(device_id)
    return render_template("device/interfaces.html", device=device[0], interfaces=interfaces)

@device_page.route("/load_interfaces", methods=["POST"])
@login_required
@token_required
@supa_auth_required
def run_load_interfaces():
    libre_device_id = request.args.get('libre_device_id')
    device_id = request.args.get('device_id', default='')
    update_device_interfaces(device_id, libre_device_id)
    return redirect(url_for("device.interfaces", device_id = device_id))

@device_page.route("/interface")
@login_required
@token_required
@supa_auth_required
def interface():
    interface_id = request.args.get('id', default='')
    interface = get_interface(interface_id)
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    return render_template("device/interface.html", device=device[0], interface=interface[0])

@device_page.route("/vlans")
@login_required
@token_required
@supa_auth_required
def device_vlans():
    device_id = request.args.get('device_id', default='')
    vlans = get_vlans(device_id)
    device = get_device(device_id)
    # return(vlans[0]['vlans'])
    return render_template("device/vlans.html", device=device[0], vlans=vlans[0]['vlans'])

@device_page.route("/advanced")
@login_required
@token_required
@supa_auth_required
def advanced():
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    client = api_client()
    info = get_awx_device(client, device_id)
    return render_template("device/advanced.html", device=device[0], info=info)
    #print(groups.results[2].name)
    # nexus = [group for group in groups.results if "nxos9000v" in group.name]
    # return(json.loads(str(nexus)))