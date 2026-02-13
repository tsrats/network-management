import os
from markupsafe import escape
from flask import Blueprint, session, render_template, request, url_for, redirect, jsonify, make_response
from app.supabase import get_pending_changes, user_context_processor, get_device, get_device_interfaces, get_interface, get_interface_by_name, update_interface_db, get_vlans, set_device_external_ids, add_new_device, get_sites, get_device_site, set_device_site, delete_device_db, set_device_awx_id, get_vlan, get_vlans_not_on_device, add_vlans_to_device, add_to_pending_table, get_template_id_by_func, search_by_device_and_port, search_by_device_and_port_libre, lock_unlock_device
from app.decorators import login_required, token_required, supa_auth_required
from app.awx import awx_redirect, api_client, get_awx_device, get_awx_device_id
from app.auth import validate_user
from app.netbox import netbox_redirect
from app.librenms import update_device_interfaces, update_device_vlans, libre_redirect
from app.radkit import exec

device_page = Blueprint("device", __name__, url_prefix="/device")
device_page.context_processor(user_context_processor)

@device_page.route("/")
@login_required
@token_required
@supa_auth_required
def device():
    """
    Root page for given device.
    """
    api = request.args.get('api', default=0)
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    if api:
        response_data = {
            "device": device[0]
        }
        return make_response(jsonify(response_data), 200)
    else:
        return render_template("device/index.html", device=device[0])

@device_page.route("/interfaces")
@login_required
@token_required
@supa_auth_required
def interfaces():
    """
    List all interfaces for this device from the DB.
    """
    api = request.args.get('api', default=0)
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    interfaces = get_device_interfaces(device_id)
    if api:
        response_data = {
            "device": device[0],
            "interfaces": interfaces
        }
        return make_response(jsonify(response_data), 200)
    else:
        return render_template("device/interfaces.html", device=device[0], interfaces=interfaces)

@device_page.route("/load_interfaces", methods=["POST"])
@login_required
@token_required
@supa_auth_required
def run_load_interfaces():
    """
    Load all interfaces with information currently found
    on the device from LibreNMS.
    """
    libre_device_id = request.args.get('libre_device_id')
    device_id = request.args.get('device_id', default='')
    update_device_interfaces(device_id, libre_device_id)
    return redirect(url_for("device.interfaces", device_id = device_id))
    
@device_page.route("/load_vlans", methods=["POST"])
@login_required
@token_required
@supa_auth_required
def run_load_vlans():
    """
    Load all VLANs currently on the device from LibreNMS.
    """
    libre_device_id = request.args.get('libre_device_id')
    device_id = request.args.get('device_id', default='')
    device_site = get_device_site(device_id)
    update_device_vlans(device_id, device_site[0]['site'], libre_device_id)
    return redirect(url_for("device.device_vlans", device_id = device_id))

@device_page.route("/interface")
@login_required
@token_required
@supa_auth_required
def interface():
    """
    Return information for given interface on given device.
    """
    api = request.args.get('api', default=0)
    interface_id = request.args.get('id', default='')
    interface = get_interface(interface_id)
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    updated = request.args.get('updated', default=False)
    vlans = get_vlans(device_id)
    if interface[0]['ifTrunk']:
        if api:
            response_data = {
                "device": device[0],
                "trunk": True,
                "interface": interface[0], 
                "updated": updated
            }
            return make_response(jsonify(response_data), 200)
        else:
            return render_template("device/interface.html", device=device[0], trunk=True,interface=interface[0], updated=updated)
    else:
        if api:
            response_data = {
                "device": device[0],
                "interface": interface[0], 
                "updated": updated
            }
            return make_response(jsonify(response_data), 200)
        else:
            return render_template("device/interface.html", device=device[0], vlans=vlans[0]['vlans'],interface=interface[0], updated=updated)

@device_page.route("/interfaces-realtime")
@login_required
@token_required
@supa_auth_required
def interfaces_realtime():
    """
    Return information for all interfaces on the device as
    they currently are, using RADkit.
    """
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    interface = request.args.get('interface', default='')
    if interface:
        int_status = exec("sh int " + escape(interface), device[0]['name'], parsed=False)
        mac_table = exec("sh mac address-table int " + escape(interface), device[0]['name'], parsed=False)
        if int_status and mac_table:
            status = int_status + "\n\n" + mac_table
            return render_template("device/device-command-output.html", device=device[0], interface=interface,status=status)
        else:
            return render_template("404.html")
    result = exec("sh int status", device[0]['name'])
    if result:
        return render_template("device/interfaces-realtime.html", device=device[0], interfaces=result['interfaces'])
    else:
        return render_template("404.html")
  
@device_page.route("/update-interface", methods=["POST"])
@login_required
@token_required
@supa_auth_required
def update_interface():
    """
    Make changes to the interface.
    """
    device_id = request.args.get('device_id', default='')
    interface_id = request.args.get('interface_id', default='')
    prevAlias = request.args.get('prevAlias', default='')
    prevVlan = request.args.get('prevVlan', default='')
    prevAdminStatus = request.args.get('prevAdminStatus', default='')
    description = request.form.get('description', default='')
    vlan = request.form.get('vlan', default='')
    enabled = request.form.get('enabled', default='')
    vlan_dict = get_vlan(vlan)
    vlan_id = vlan_dict[0]['vlan_id']
    update = {"id": interface_id, "device_id": device_id, "ifAlias": description, "ifVlan": vlan_id, "ifAdminStatus": enabled}
    response = update_interface_db(update)
    template_id =  get_template_id_by_func("update_interface")['awx_template_id']
    change_body = {"ifName": response[0]['ifName'], "ifVlan": response[0]['ifVlan'], "ifAlias": response[0]['ifAlias'], "ifAdminStatus": response[0]['ifAdminStatus']}
    previous_values = {"ifName": response[0]['ifName'], "ifVlan": prevVlan, "ifAlias": prevAlias, "ifAdminStatus": prevAdminStatus}
    pending_change = {"device_id": device_id, "template_id": template_id, "change_body": change_body, "previous_values": previous_values, "revert_url": "device.revert_interface"}
    add_to_pending_table(pending_change)
    return redirect(url_for("device.interface", id=interface_id, device_id=device_id, updated=True))
    
@device_page.route("/revert-interface")
@login_required
@token_required
@supa_auth_required
def revert_interface():
    """
    Revert changes to the interface.
    """
    change_id =  request.args.get('change_id', default='')
    change = get_pending_changes(change_id)[0]
    if change:
        device_id = change['device_id']
        ifName = change['previous_values']['ifName']
        interface_id = get_interface_by_name(device_id, ifName)
        ifAlias = change['previous_values']['ifAlias']
        ifVlan = change['previous_values']['ifVlan']
        ifAdminStatus = change['previous_values']['ifAdminStatus']
        update = {"id": interface_id[0]['id'], "device_id": device_id, "ifAlias": ifAlias, "ifVlan": ifVlan, "ifAdminStatus": ifAdminStatus}
        response = update_interface_db(update)
        if response:
            return(redirect(url_for("deploy.deploy_home")))
        else:
            return render_template("404.html")
            
@device_page.route("/search-by-interface")
@login_required
@token_required
@supa_auth_required
def search_by_interface():
    """
    Search for device and port results based on 
    device and interface name
    """
    switch =  request.args.get('switch', default='')
    if switch[-3:] == "edu":
        switch = switch.split(".")[0]
    port =  request.args.get('port', default='')
    prefixes = os.environ.get("ND_PORT_PREFIXES", "[]")
    for prefix in prefixes:
        if port.startswith(prefix):
            port = port[len(prefix):]
    port_id,device_id = search_by_device_and_port(switch, port)
    if port_id:
        return(redirect(url_for("device.interface", id=port_id, device_id=device_id)))
    else:
        return render_template("404.html")

@device_page.route("/interface-on-libre")
@login_required
@token_required
@supa_auth_required
def interface_on_libre():
    """
    Search for device and port results based on 
    device and interface name in librenms
    """
    switch =  request.args.get('switch', default='')
    if switch[-3:] == "edu":
        switch = switch.split(".")[0]
    port =  request.args.get('port', default='')
    prefixes = os.environ.get("ND_PORT_PREFIXES", "[]")
    for prefix in prefixes:
        if port.startswith(prefix):
            port = port[len(prefix):]
    libre_port_id,libre_device_id = search_by_device_and_port_libre(switch, port)
    if libre_port_id:
        url = libre_redirect()
        return redirect(url + "/device/device=" + str(libre_device_id) + "/tab=port/port=" + str(libre_port_id) + "/")
    else:
        return render_template("404.html")

@device_page.route("/vlans")
@login_required
@token_required
@supa_auth_required
def device_vlans():
    """
    Return all vlans from DB associated to this device. Also provide list
    of VLANs from device's site which are not yet associated to device.
    """
    device_id = request.args.get('device_id', default='')
    vlans = get_vlans(device_id)
    device = get_device(device_id)
    site = get_device_site(device_id)
    vlans_missing = get_vlans_not_on_device(device_id, site[0]['site'])
    return render_template("device/vlans.html", device=device[0], vlans=vlans[0]['vlans'], vlans_missing=vlans_missing)
    
@device_page.route("/vlans-realtime")
@login_required
@token_required
@supa_auth_required
def vlans_realtime():
    """
    Return information for all vlans on the device as
    they currently are, using RADkit.
    """
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    vlan = request.args.get('vlan', default='')
    if vlan:
        status = exec("sh mac address-table vlan " + escape(vlan), device[0]['name'], parsed=False)
        if status:
            return render_template("device/device-command-output.html", device=device[0], interface=interface,status=status)
        else:
            return render_template("404.html")
    result = exec("sh vlan", device[0]['name'])
    if result:
        return render_template("device/vlans-realtime.html", device=device[0], vlans=result['vlans'])
    else:
        return render_template("404.html")
    
@device_page.route("/add-vlans", methods=["POST"])
@login_required
@token_required
@supa_auth_required
def add_vlans():
    """
    Associate list of submitted IDs on the DB for given device.
    """
    device_id = request.args.get('device_id', default='')
    new_vlans = request.form.getlist('vlans')
    vlans_to_add = []
    for new_vlan in new_vlans:
        vlans_to_add.append({"device_id": device_id, "vlan_id": new_vlan})
    add_vlans_to_device(vlans_to_add)
    return redirect(url_for('device.device_vlans', device_id=device_id))

@device_page.route("/device-on-awx")
@login_required
@token_required
@supa_auth_required
def device_on_awx():
    """
    Redirect to the device's page on AWX.
    """
    awx_device_id = request.args.get('awx_device_id')
    url = awx_redirect()
    return redirect(url + "#/hosts/" + awx_device_id + "/details")

@device_page.route("/device-jobs-on-awx")
@login_required
@token_required
@supa_auth_required
def device_jobs_on_awx():
    """
    Redirect to the device's page on AWX.
    """
    awx_device_id = request.args.get('awx_device_id')
    url = awx_redirect()
    return redirect(url + "#/hosts/" + awx_device_id + "/jobs")
        
@device_page.route("/job-on-awx")
@login_required
@token_required
@supa_auth_required
def job_on_awx():
    """
    Redirect to the job's page on AWX.
    """
    awx_job_id = request.args.get('awx_job_id')
    url = awx_redirect()
    return redirect(url + "#/jobs/playbook/" + awx_job_id + "/details")
        
@device_page.route("/device-on-libre")
@login_required
@token_required
@supa_auth_required
def device_on_libre():
    """
    Redirect to the device's page on LibreNMS.
    """
    libre_device_id = request.args.get('libre_device_id')
    url = libre_redirect()
    return redirect(url + "/device/device=" + libre_device_id + "/")
    
@device_page.route("/device-on-netbox")
@login_required
@token_required
@supa_auth_required
def device_on_netbox():
    """
    Redirect to the device's page on Netbox.
    """
    netbox_device_id = request.args.get('netbox_device_id')
    url = netbox_redirect()
    return redirect(url + "/dcim/devices/" + netbox_device_id + "/")
    
@device_page.route("/edit-id", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def edit_device_id():
    """
    Updates all provided IDs in the DB to reflect the value given
    from other systems.
    """
    device_id = request.args.get('device_id')
    awx_device_id = request.form.get('AWX_edit')
    libre_device_id = request.form.get('Libre_edit')
    netbox_device_id = request.form.get('Netbox_edit')
    set_device_external_ids(device_id, awx_device_id, libre_device_id, netbox_device_id)
    return redirect(url_for('device.advanced', device_id=device_id))
    
@device_page.route("/add-new-device", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def new_device():
    """
    Route to add all the required parts of a device to the DB.
    """
    device_info = request.form.get('device')
    device_name = device_info.split(',')[0]
    libre_device_id = device_info.split(',')[1]
    device_ip = device_info.split(',')[2]
    netbox_device_id = device_info.split(',')[3]
    site_name = device_info.split(',')[4]
    response = add_new_device(device_name, device_ip, libre_device_id, netbox_device_id)
    device_id = response[0]['id']
    api_client_connection = api_client()
    awx_id = get_awx_device_id(api_client_connection, device_name)
    set_device_awx_id(awx_id, device_id)
    set_device_site(device_id, site_name)
    update_device_interfaces(device_id, libre_device_id)
    update_device_vlans(device_id, site_name, libre_device_id)
    return redirect(url_for('device.device', device_id=device_id))
    
@device_page.route("/delete-device", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def delete_device():
    """
    Privleged route for cleaning up devices from the
    DB for troubleshooting/development/etc
    """
    device_id = request.form.get('device')
    session['response'] = delete_device_db(device_id)
    return redirect(url_for('admin'))
    
@device_page.route("/set-device-site", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def device_site():
    """
    Sets the device's site name for use when assigning
    VLANs to the device.
    """
    device_id = request.args.get('device_id', default='')
    site_name = request.form.get('site', default='')
    set_device_site(device_id, site_name)
    return redirect(url_for('device.advanced', device_id=device_id))
    
@device_page.route("/set-awx-id", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def set_awx_id():
    """
    Requests the AWX ID based on the device name from AWX API
    and sets it into the DB for the device.
    """
    device_id = request.args.get('device_id', default='')
    device = get_device(device_id)
    api_client_connection = api_client()
    awx_id = get_awx_device_id(api_client_connection, device[0]['name'])
    set_device_awx_id(awx_id, device_id)
    return redirect(url_for('device.advanced', device_id=device_id))
    
@device_page.route("/lock_device")
@login_required
@token_required
@supa_auth_required
def lock_device():
    """
    Checks if the current user is an admin, and if so swaps the lock status
    of the given device
    """
    admin_groups = os.environ.get("ADMIN_GROUPS", "")
    allowed = validate_user(admin_groups)
    if allowed:
        device_id = request.args.get('device_id', default='')
        if device_id:
            lock_unlock_device(device_id)
            return redirect(url_for('device.advanced', device_id=device_id))
        else:
            return render_template("404.html")
    else:
        return render_template("403.html")

@device_page.route("/advanced", methods=["GET", "POST"])
@login_required
@token_required
@supa_auth_required
def advanced():
    """
    Catchall page for advanced options for the device.
    """
    try:
        if request.form.get('device_id'):
            device_id = request.form.get('device_id', default='')
        else:
            device_id = request.args.get('device_id', default='')
    except NameError:
        device_id = request.args.get('device_id', default='')
    if not device_id:
        return redirect(url_for('devices'))
    device = get_device(device_id)
    awx_info = bool(request.args.get('awx_info'))
    job_results = bool(request.args.get('job_results'))
    sites = get_sites()
    device_site = get_device_site(device_id)
    if awx_info == 1:
        client = api_client()
        info = get_awx_device(client, device_id)
        return render_template("device/advanced.html", device=device[0], info=info)
    elif job_results == 1:
        client = api_client()
        results = get_awx_device(client, device_id)
        if not results:
            return render_template("device/job_results.html", device=device[0])
        results = results['results'][0]
        jobs = []
        summary_fields =  results['summary_fields']
        for result in summary_fields['recent_jobs']:
            jobs.append({'id': result['id'], 'finished': result['finished'], 'name': result['name'], 'status': result['status']})
        return render_template("device/job_results.html", device=device[0], jobs=jobs)
    else:
        return render_template("device/advanced.html", device=device[0], sites=sites, device_site=device_site[0])
    #print(groups.results[2].name)
    # nexus = [group for group in groups.results if "nxos9000v" in group.name]
    # return(json.loads(str(nexus)))