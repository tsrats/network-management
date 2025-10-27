import os
import base64
import uuid
import inspect
from flask import g, session
from werkzeug.local import LocalProxy
from supabase.client import Client, ClientOptions
from app.flask_storage import FlaskSessionStorage
from gotrue.errors import AuthApiError, AuthRetryableError
from cryptography.fernet import Fernet

url = os.environ.get("SUPABASE_URL", "")
key = os.environ.get("SUPABASE_KEY", "")
app_name = os.environ.get("APP_NAME", "Network Management")

# FERNET (used to encrypt the AWX token before persisting)
FERNET_KEY = os.getenv("FERNET_KEY", "")
fernet = Fernet(FERNET_KEY)

def get_supabase() -> Client:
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

def user_context_processor():
    try:
        resp = supabase.auth.get_user()
        user = resp.user if resp is not None else None
        return dict(user=user, app_name=app_name)
    except (AuthApiError, AuthRetryableError):
        return dict(user=None, app_name=app_name)
        
def insert_token_for_user(access_token, refresh_token):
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

def get_token_by_user():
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

def audit_action(action):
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

def get_audit_log(id = 0):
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
    
def get_devices():
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("*")
        .execute()
    )
    resp = response.data
    return(resp)
    
def get_device(id):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("*")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def get_device_awx_id(id):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("awx_device_id")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def set_device_awx_id(awx_device_id, id):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .upsert({"awx_device_id": awx_device_id, "id": id})
        .execute()
    )
    resp = response.data
    return(resp)
   
def check_device_by_libre_id(id):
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
    
def add_new_device(name, ip, libre_id, netbox_id):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .insert({'libre_device_id': libre_id, "netbox_device_id": netbox_id, "name": name, "ip": ip, "status": "New"})
        .execute()
    )
    resp = response.data
    audit_action(resp)
    return(resp)
    
def delete_device_db(device_id):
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
    
def set_device_external_ids(id, awx_device_id, libre_id, netbox_id):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .upsert({"awx_device_id": awx_device_id, "libre_device_id": libre_id, "netbox_device_id": netbox_id, "id": id})
        .execute()
    )
    audit_action(response.data)
    return(response)
    
def get_device_interfaces(id):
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
    
def load_device_interfaces(id, interfaces):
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
    
def get_interface(id):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("interfaces")
        .select("*")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def load_device_vlans(device_id, device_site, vlans):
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

def get_vlans(device_id = 0, site = 0):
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
    
def add_vlans_to_device(vlans_to_add):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("device_vlans")
        .upsert(vlans_to_add)
        .execute()
    )
    resp = response.data
    audit_action(resp)
    return(resp)  

def get_vlans_not_on_device(device_id, site):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.rpc('vlans_not_on_device', { "currid": device_id, "currsite": site})
        .execute()
    )
    resp = response.data
    return(resp)
        
def get_vlan(id):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("vlans")
        .select("*")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def load_vlans(vlans):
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
    
def get_sites():
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("sites")
        .select("*")
        .execute()
    )
    resp = response.data
    return(resp)
    
def get_device_site(id):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .select("site")
        .match({"id": id})
        .execute()
    )
    resp = response.data
    return(resp)
    
def set_device_site(id, site):
    supabase.postgrest.auth(token=session['supa_token'])
    response = (
        supabase.table("devices")
        .upsert({"id": id, "site": site})
        .execute()
    )
    resp = response.data
    audit_action(resp)
    return(resp)