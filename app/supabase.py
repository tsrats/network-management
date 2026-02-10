import os
import base64
import uuid
import inspect
from flask import g, session
from postgrest import APIError
from werkzeug.local import LocalProxy
from supabase import create_client
from supabase.client import Client, ClientOptions
from supabase_auth.errors import AuthApiError, AuthRetryableError
from app.flask_storage import FlaskSessionStorage
from cryptography.fernet import Fernet

url = os.environ.get("SUPABASE_URL", "")
key = os.environ.get("SUPABASE_KEY", "")
app_name = os.environ.get("APP_NAME", "Network Management")

# FERNET (used to encrypt the AWX token before persisting)
FERNET_KEY = os.getenv("FERNET_KEY", "")
fernet = Fernet(FERNET_KEY)

def get_supabase() -> Client:
    """
    Creates client connection for supabase
    """
    if "supabase" not in g:
        g.supabase = Client(
            url,
            key,
            options=ClientOptions(
                storage=FlaskSessionStorage(),
                flow_type="pkce"
            ),
        )
    return g.supabase

supabase: Client = LocalProxy(get_supabase)

def user_context_processor() -> dict:
    """
    Returns the context of the user and app. Clears session data
    if error is returned from supabase.
    """
    try:
        resp = supabase.auth.get_user()
        user = resp.user if resp is not None else None
        try:
            if 'supa_token' in session:
                global_pending_changes = bool(get_all_pending_status())
            else:
                global_pending_changes = False
        except (APIError):
            global_pending_changes = False
        return dict(user=user, app_name=app_name, global_pending_changes=global_pending_changes)
    except (AuthApiError, AuthRetryableError):
        return dict(user=None, app_name=app_name)
        
def insert_token_for_user(access_token: str, refresh_token: str) -> None:
    """
    Adds AWX tokens for user into DB
    """
    try:
        resp = supabase.auth.get_user()
        user = resp.user if resp is not None else None
        id = user.id if user is not None else None
        
        access_enc = fernet.encrypt(access_token.encode())
        access_encoded = base64.b64encode(access_enc).decode()
        refresh_enc = fernet.encrypt(refresh_token.encode())
        refresh_encoded = base64.b64encode(refresh_enc).decode()
        if id:
            session = supabase.auth.get_session()
            token = session.access_token
            if token:
                supabase.postgrest.auth(token=token)
                response = (
                    supabase.table("awx_tokens")
                    .upsert({"awx_token":access_encoded, "refresh_token":refresh_encoded, "user_id": id})
                    .execute()
                )
                resp = response.data
                if resp:
                    return "Tokens saved"
                else:
                    return "Tokens save failed"   
            else:
                return "No tokens found"
        else:
            return "No ID Found"   
    except (AuthApiError, AuthRetryableError):
        return "Other error occured"    

def get_token_by_user() -> str:
    """
    Gets AWX access token for user
    """
    try:
        resp = supabase.auth.get_user()
        user = resp.user if resp is not None else None
        id = user.id if user is not None else None
        
        if id:
            auth_session = supabase.auth.get_session()
            token = auth_session.access_token
            if token:
                id = uuid.UUID(id)
                supabase.postgrest.auth(token=token)
                response = (
                    supabase.table("awx_tokens")
                    .select("*")
                    .match({"user_id": id})
                    .execute()
                )
                resp = response.data
                if resp:
                    result = resp[0]["awx_token"]
                    raw = base64.b64decode(result)
                    token = fernet.decrypt(raw).decode()
                    session['awx_token'] = token
                    return(token)
                else:
                    return None  
            else:
                return "No access token found"
        else:
            return "No ID Found"   
    except (AuthApiError, AuthRetryableError):
        return "Other error occured"    
        
def get_pretty_name(internal_name: str) -> str:
    """
    Takes the name of an internal column and returns a user
    friendly value to display in output.
    """
    resp = supabase.auth.get_user()
    response = (
        supabase.table("name_mapping")
        .select("pretty_name")
        .match({"internal_name": internal_name})
        .execute()
    )
    resp = response.data
    return(resp[0]['pretty_name'])
    
def audit_action(action: dict) -> None:
    """
    Adds CRUD action done from referring function
    to the audit table
    """
    resp = supabase.auth.get_user()
    user = resp.user if resp is not None else None
    function = inspect.stack()[1].function
    response = (
        supabase.table("audit_log")
        .insert({"user_id": user.id, "action": action, "function": function})
        .execute()
    )
    resp = response.data
    return(resp)

def get_audit_log(id: int = 0) -> dict:
    """
    Returns values from the CRUD action for given
    audit table row
    """
    supabase.postgrest.auth(token=session['supa_token'])
    if id:
        response = (
            supabase.table("audit_log")
            .select("*, users(*)")
            .eq("id", id)
            .order("created_at", desc=True)
            .execute()
        )
    else: 
        response = (
            supabase.table("audit_log")
            .select("*, users(*)")
            .order("created_at", desc=True)
            .execute()
        )
    resp = response.data
    return(resp)
    
def get_devices() -> dict:
    """
    Returns all rows of devices
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("*")
        .order("name", desc=False)
        .execute()
    )
    resp = response.data
    return(resp)
    
def get_device(id: int) -> dict:
    """
    Returns row for given device id
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("*")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def get_pending_status(id: int) -> bool:
    """
    Returns boolean for given device id if it has pending
    changes or not.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices_with_pending")
        .select("*")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)

def get_all_pending_status() -> bool:
    """
    Returns boolean if any device has pending
    changes or not.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices_with_pending")
        .select("*")
        .execute()
    )
    resp = response.data
    return(resp)
    
def get_device_name(id: int) -> int:
    """
    Returns device name which matches AWX
    for given device id
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("name")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp[0]['name'])
    
def get_device_awx_id(id: int) -> int:
    """
    Returns AWX device ID for given device id
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("awx_device_id")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def set_device_awx_id(awx_device_id: int, id: int) -> None:
    """
    Sets AWX device ID for given device id. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .upsert({"awx_device_id": awx_device_id, "id": id})
        .execute()
    )
    resp = response.data
    return(resp)
   
def check_device_by_libre_id(id: int) -> bool:
    """
    Returns bool if device with given LibreNMS id exists
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("*")
        .match({"libre_device_id": id})
        .execute()
    )
    if response.data:
        return 1
    else:
        return 0
    
def add_new_device(name: str, ip: int, libre_id: int, netbox_id: int) -> None:
    """
    Adds a new device with required IP, librenms ID and 
    Netbox ID. Returns device row including device ID. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .insert({'libre_device_id': libre_id, "netbox_device_id": netbox_id, "name": name, "ip": ip})
        .execute()
    )
    resp = response.data
    audit_action(resp)
    return(resp)
    
def delete_device_db(device_id: int) -> dict:
    """
    Deletes all records of given device ID from interfaces,
    device-vlan join  and devices tables. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    resp = []
    interfaces = (
        supabase.table("interfaces")
        .delete()
        .eq("device_id", device_id)
        .execute()
    )
    for result in interfaces.data:
        resp.append(result)
    vlans = (
        supabase.table("device_vlans")
        .delete()
        .eq("device_id", device_id)
        .execute()
    )
    for result in vlans.data:
        resp.append(result)
    device = (
        supabase.table("devices")
        .delete()
        .eq("id", device_id)
        .execute()
    )
    for result in device.data:
        resp.append(result)
    audit_action(resp)
    return(resp)
    
def set_device_external_ids(id: int, awx_device_id: int, libre_id: int, netbox_id: int) -> None:
    """
    Sets IDs from AWX, LibreNMS and Netbox for given
    local device id. Returns dict of row. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .upsert({"awx_device_id": awx_device_id, "libre_device_id": libre_id, "netbox_device_id": netbox_id, "id": id})
        .execute()
    )
    audit_action(response.data)
    return(response)
    
def lock_unlock_device(id: int) -> None:
    """
    Flip the boolean value for admin_locked on given device_id to
    enable or disable 2 user deployment
    """
    supabase.postgrest.auth(token=session['supa_token'])
    current = (
        supabase.table("devices")
        .select("admin_locked")
        .eq("id", id)
        .execute()
    )
    response = (
        supabase.table("devices")
        .update({"admin_locked": not current.data[0]["admin_locked"]})
        .eq("id", id)
        .execute()
    )
    audit_action(response.data)
    return(response)
    
def get_device_lock_status(id: int) -> bool:
    """
    Return if the device is admin locked or not
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("admin_locked")
        .eq("id", id)
        .execute()
    )
    return(response.data[0]['admin_locked'])
    
def get_device_interfaces(id: int) -> dict:
    """
    Returns all rows from interfaces table
    for given device id
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("interfaces")
        .select("*")
        .match({"device_id": id})
        .order("port_id")
        .execute()
    )
    resp = response.data
    return(resp)
    
def load_device_interfaces(id: int, interfaces: dict) -> None:
    """
    Takes interfaces dict returned from LibreNMS API and 
    saves to the interfaces table for given device id. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    audit_log = []
    for interface in interfaces:
        interface['device_id'] = id
        result = (
            supabase.table("interfaces")
            .select("id")
            .match({"port_id": interface['port_id']})
            .execute()
        )
        if not result.data:
            response = (
                supabase.table("interfaces")
                .insert(interface)
                .execute()
            )
            audit_log.append(response.data[0])
        else:
            interface['id'] = result.data[0]['id']
            response = (
                supabase.table("interfaces")
                .upsert(interface)
                .execute()
            )
            audit_log.append(response.data[0])
    audit_action(audit_log)
    return(response)
    
def get_interface(id: int) -> dict:
    """
    Returns interface row given interface id
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("interfaces")
        .select("*")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)

def get_interface_by_name(device_id: int, if_name: str) -> dict:
    """
    Returns interface row given interface id
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("interfaces")
        .select("*")
        .match({"device_id": device_id, "ifName": if_name})
        .execute()
    )
    resp = response.data
    return(resp)
    
def update_interface_db(update: dict) -> None:
    """
    Updates interface in the DB with the given description, vlan id and admin status dict.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("interfaces")
        .upsert(update)
        .execute()
    )
    resp = response.data
    audit_action(resp)
    return(resp)
    
def load_device_vlans(device_id: int, device_site: str, vlans: dict) -> None:
    """
    Loads given vlans dict from given device site into device_vlans
    table for given device id. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    audit_log = []
    if device_site != "Default":
        site_list = '("' + device_site + '","Default")'
    else:
        site_list = '("Default")'
    for vlan in vlans:
        result = (
            supabase.table("device_vlans")
            .select("vlan_id")
            .match({"device_id": device_id, "vlan_id": vlan['vlan_vlan']})
            .execute()
        )
        if not result.data:
            check_vlan = (
                supabase.table("vlans")
                .select("id")
                .match({"vlan_id": vlan['vlan_vlan']})
                .filter("site", "in", site_list)
                .execute()
            )
            if check_vlan.data:
                vlan_id = check_vlan.data[0]['id']
                response = (
                    supabase.table("device_vlans")
                    .upsert({"device_id": device_id, "vlan_id": vlan_id})
                    .execute()
                )
                audit_log.append(response.data[0])
    audit_action(audit_log)
    return(response)

def get_vlans(device_id: int = 0, site: str = 0) -> dict:
    """
    Returns all rows from vlans table for
    optional device id or optional site
    """
    supabase.postgrest.auth(token=session['supa_token'])
    if device_id != 0:
        response = (
            supabase.table("devices")
            .select("vlans(*)")
            .match({"id": device_id})
            .order("site, vlan_id", desc=False, foreign_table="vlans")
            .execute()
        )
    elif site != 0:
        response = (
            supabase.table("vlans")
            .select("*")
            .match({"site": site})
            .order("site, vlan_id", desc=False)
            .execute()
        )
    else:
        response = (
        supabase.table("vlans")
        .select("*")
        .order("site, vlan_id", desc=False)
        .execute()
    )
    resp = response.data
    return(resp)
    
def add_vlans_to_device(vlans_to_add: dict) -> None:
    """
    Loads given vlans dict (device_id and vlan_id) 
    into device_vlans table. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("device_vlans")
        .upsert(vlans_to_add)
        .execute()
    )
    resp = response.data
    audit_action(resp)
    return(resp)  

def get_vlans_not_on_device(device_id: int, site: str) -> dict:
    """
    Returns dict of ids for vlans from given site
    not yet associated to given device id
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.rpc('vlans_not_on_device', { "currid": device_id, "currsite": site})
        .execute()
    )
    resp = response.data
    return(resp)
        
def get_vlan(id: int) -> dict:
    """
    Returns vlan dict for given id
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("vlans")
        .select("*")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def load_vlans(vlans: dict) -> None:
    """
    Load given vlans dict returned by NetboxAPI 
    into vlans table. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    audit_log = []
    for vlan in vlans:
        result = (
            supabase.table("vlans")
            .select("id")
            .match({"vlan_id": vlan['vlan_id'], "site": vlan['site']})
            .execute()
        )
        if not result.data:
            response = (
                supabase.table("vlans")
                .insert(vlan)
                .execute()
            )
            audit_log.append(response.data[0])
        else:
            vlan['id'] = result.data[0]['id']
            response = (
                supabase.table("vlans")
                .upsert(vlan)
                .execute()
            )
            audit_log.append(response.data[0])
    audit_action(audit_log)
    return(response)
    
def get_sites() -> dict:
    """
    Returns all rows from sites view
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("sites")
        .select("*")
        .execute()
    )
    resp = response.data
    return(resp)
    
def get_device_site(id: int) -> str:
    """
    Returns site from devices table
    for given device id
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("site")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def set_device_site(id: int, site: str) -> None:
    """
    Sets the site for given device id. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .upsert({"id": id, "site": site})
        .execute()
    )
    resp = response.data
    audit_action(resp)
    return(resp)

def get_template_by_id(id: int) -> dict:
    """
    Returns row from DB for given local template id.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("templates")
        .select("*")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def get_template_by_awx_id(id: int) -> dict:
    """
    Returns row from DB for given awx template id.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("templates")
        .select("*, funcs_using_templates(name)")
        .match({"awx_id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def load_templates_db(templates: dict) -> None:
    """
    Imports all AWX templates into the DB. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    audit_log = []
    for template in templates:
        result = (
            supabase.table("templates")
            .select("id")
            .match({"awx_id": template['id']})
            .execute()
        )
        if not result.data:
            response = (
                supabase.table("templates")
                .insert({"awx_id": template['id'], "name": template['name'], "awx_description": template['description']})
                .execute()
            )
            audit_log.append(response.data[0])
        else:
            response = (
                supabase.table("templates")
                .upsert({"id": result.data[0]['id'], "awx_id": template['id'], "name": template['name'], "awx_description": template['description']})
                .execute()
            )
            audit_log.append(response.data[0])
    audit_action(audit_log)
    return(response)
        
def get_pending_changes(change_id: int = 0, device_id: int = 0, all: bool = False) -> dict:
    """
    Returns pending changes from pending_changes
    table, filted by optional device id if given.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    if change_id:
        response = (
            supabase.table("pending_changes")
            .select("*")
            .match({"id": change_id})
            .execute()
        )
    elif device_id:
        response = (
            supabase.table("pending_changes")
            .select("*")
            .match({"device_id": device_id, "confirmed": False, "discarded": False})
            .order("id")
            .execute()
        )
    elif all:
        response = (
            supabase.table("pending_changes")
            .select("*")
            .order("id", desc=True)
            .execute()
        )
    else:
        response = (
            supabase.table("pending_changes")
            .select("*")
            .match({"confirmed": False, "discarded": False})
            .order("id")
            .execute()
        )
    resp = response.data
    return(resp)
    
def add_to_pending_table(pending_change: dict) -> None:
    """
    Adds given dict to pending_changes table. Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    resp = supabase.auth.get_user()
    user = resp.user if resp is not None else None
    pending_change['user_id'] = user.id
    response = (
        supabase.table("pending_changes")
        .insert(pending_change)
        .execute()
    )
    resp = response.data
    audit_action(resp)
    return(resp)

def check_if_user_can_push(id: int) -> bool:
    """
    Takes a given change ID and checks if the user trying to push is the
    same user who made the change
    """
    supabase.postgrest.auth(token=session['supa_token'])
    resp = supabase.auth.get_user()
    curruser = resp.user if resp is not None else None
    change_user = (
        supabase.table("pending_changes")
        .select("user_id")
        .match({"id": id})
        .execute()
    )
    if curruser.id == change_user.data[0]['user_id']:
        return 0
    else:
        return 1
    

def get_awx_template_id(id: int) -> int:
    """
    Returns AWX Job Template ID for given local ID
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("templates")
        .select("awx_id")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp[0]['awx_id'])
    
def set_change_status(id: int, status: str) -> None:
    """
    Sets given change id's status to True for given status.
    Action audited.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("pending_changes")
        .update({status: True})
        .eq("id", id)
        .execute()
    )
    resp = response.data
    resp[0]['status_changed'] = status
    audit_action(resp)
    return(resp)
    
def set_change_status_anon(id: int, status: str) -> None:
    """
    Sets given change id's status to True for given status.
    Done as anon user in separate thread and not audited. 
    """
    url = os.environ.get("SUPABASE_URL", "")
    key = os.environ.get("SUPABASE_KEY", "")
    supabase: Client = create_client(url, key)
    response = (
        supabase.table("pending_changes")
        .update({status: True})
        .eq("id", id)
        .execute()
    )
    resp = response.data
    # print("DEBUG: " + str(resp))
    # resp[0]['status_changed'] = status
    # audit_action(resp)
    return(resp)
    
def search_by_interface_description(ifAlias: str) -> dict:
    """
    Searches the interfaces table for all instances of the given
    string, case insensitive, and returns back a dict of the device
    name, device id, interface name, interface id, and the ifAlias
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("interfaces")
        .select("id, device_id, ifName, ifAlias, ifAdminStatus")
        .ilike("ifAlias", f"%{ifAlias}%")
        .execute()
    )
    return(response.data)
    
def search_by_device_and_port(switch: str, port: str) -> dict:
    """
    Search for the given device name and switch module/port string
    to return device id and port id.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    device_id = (
        supabase.table("devices")
        .select("id")
        .eq("name", switch)
        .execute()
    )
    if device_id.data:
        response = (
            supabase.table("interfaces")
            .select("id")
            .eq("device_id", int(device_id.data[0]['id']))
            .ilike("ifName", f"%{port}")
            .not_.ilike("ifName", "ii%")
            .execute()
        )
        if response.data:
            return(int(response.data[0]['id']), int(device_id.data[0]['id']))
        else:
            return(None,None)
    else:
        return(None,None)
        
def search_by_device_and_port_libre(switch: str, port: str) -> dict:
        """
        Search for the given device name and switch module/port string
        to return device id and port id.
        """
        supabase.postgrest.auth(token=session['supa_token'])
        device_id = (
            supabase.table("devices")
            .select("id", "libre_device_id")
            .eq("name", switch)
            .execute()
        )
        if device_id.data:
            response = (
                supabase.table("interfaces")
                .select("port_id")
                .eq("device_id", int(device_id.data[0]['id']))
                .ilike("ifName", f"%{port}")
                .not_.ilike("ifName", "ii%")
                .execute()
            )
            if response.data:
                return(int(response.data[0]['port_id']), int(device_id.data[0]['libre_device_id']))
            else:
                return(None,None)
        else:
            return(None,None)
    
def get_functions_using_templates() -> list:
    """
    Returns a list of all the functions the app has which require
    AWX templates to operate.
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("funcs_using_templates")
        .select("*")
        .order("name", desc=False)
        .execute()
    )
    return(response.data)
    
def link_template_to_function(template_id: int, function: str) -> bool:
    """
    Links an AWX template to an application function so that the 
    function knows which AWX template to call
    """
    supabase.postgrest.auth(token=session['supa_token'])
    existing = get_template_id_by_func(function)
    print(existing)
    if existing:
        response = (
            supabase.rpc('set_func_to_null', { "name": existing['name']})
            .execute()
        )
    response = (
        supabase.table("funcs_using_templates")
        .update({"awx_template_id": template_id})
        .eq("name", function)
        .execute()
    )
    resp = response.data
    audit_action(resp)
    return(resp)
    
def get_template_id_by_func(func_name: str) -> int:
    """
    Return a local template ID to be used for the given function name
    """
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("funcs_using_templates")
        .select("awx_template_id", "name")
        .eq("name", func_name)
        .execute()
    )
    if response.data[0]:
        return(response.data[0])
    else:
        return(False)