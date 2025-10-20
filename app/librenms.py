import os
import json
import requests
from app.supabase import load_device_interfaces, load_device_vlans, check_device_by_libre_id
from app.netbox import nb_client, netbox_get_device

def libre_redirect():
    url = os.environ.get("LIBRE_HOST", "")
    return url
    
def get_new_devices_by_group(group):
    base_url = os.environ.get("LIBRE_HOST", "")
    token = os.environ.get("LIBRE_TOKEN", "")
    
    headers = {"X-Auth-Token": token}
    url = base_url + "/api/v0/devicegroups/" + group
    r = requests.get(url, headers=headers)
    text = json.loads(r.text)
    if text['status'] != "ok":
        return(0)
        
    devices = []
    nb = nb_client()
    
    for device in text['devices']:
        existing = check_device_by_libre_id(device['device_id'])
        if not existing:
            url = base_url + "/api/v0/devices/" + str(device['device_id'])
            r = requests.get(url, headers=headers)
            text = json.loads(r.text)
            if text['status'] != "ok":
                return(0)
                
            d = text['devices'][0]
            netbox_info = netbox_get_device(nb, d['sysName'])
            if netbox_info['site']['name'] == "Other":
                site = "Default"
            else:
                site = netbox_info['site']['name']
            devices.append({"Libre_id": d['device_id'], "Device_name": d['sysName'], "Device_ip": d['ip'], "Netbox_id": netbox_info['id'], "Site": site})

    return(devices)

def update_device_interfaces(device_id, libre_device_id):
    base_url = os.environ.get("LIBRE_HOST", "")
    token = os.environ.get("LIBRE_TOKEN", "")
    
    headers = {"X-Auth-Token": token}
    url = base_url + "/api/v0/devices/" + libre_device_id + "/ports?columns=ifName%2Cport_id%2CifAlias%2CifVlan%2CifTrunk"
    r = requests.get(url, headers=headers)
    text = json.loads(r.text)
    if text['status'] != "ok":
        return(0)
        
    load_device_interfaces(device_id, text['ports'])
    
def update_device_vlans(device_id, device_site, libre_device_id):
    base_url = os.environ.get("LIBRE_HOST", "")
    token = os.environ.get("LIBRE_TOKEN", "")
    
    headers = {"X-Auth-Token": token}
    url = base_url + "/api/v0/devices/" + libre_device_id + "/vlans?columns=vlan_vlan"
    r = requests.get(url, headers=headers)
    text = json.loads(r.text)
    if text['status'] != "ok":
        return(0)
        
    load_device_vlans(device_id, device_site, text['vlans'])
        
def get_port_by_mac(mac):
    base_url = os.environ.get("LIBRE_HOST", "")
    token = os.environ.get("LIBRE_TOKEN", "")
    
    headers = {"X-Auth-Token": token}
    url = base_url + "/api/v0/resources/fdb/" + mac.replace(":","")
    r = requests.get(url, headers=headers)
    text = json.loads(r.text)
    if text['status'] != "ok":
        return(0)
        
    results = []
    
    for result in text['ports_fdb']:
        if result['port_id'] != 0:
            port_url = base_url + "/api/v0/ports/" + str(result['port_id'])
            r = requests.get(port_url, headers=headers)
            text = json.loads(r.text)
            port = text['port'][0]['ifAlias']
            port_name = text['port'][0]['ifName']
            
            device_url = base_url + "/api/v0/devices/" + str(result['device_id'])
            r = requests.get(device_url, headers=headers)
            text = json.loads(r.text)
            device = text['devices'][0]['hostname']
    
            results.append({"port": port, "name": port_name, "device": device, "port_id": result['port_id'], "device_id": result['device_id']})
    
    return(results)
    
def get_port_by_ip(ip):
    base_url = os.environ.get("LIBRE_HOST", "")
    token = os.environ.get("LIBRE_TOKEN", "")
    
    headers = {"X-Auth-Token": token}
    url = base_url + "/api/v0/resources/ip/arp/" + ip
    r = requests.get(url, headers=headers)
    text = json.loads(r.text)
    if not text['arp']:
        return(0, 0)

    results = []
    
    for result in text['arp']:
        port_url = base_url + "/api/v0/ports/" + str(result['port_id'])
        r = requests.get(port_url, headers=headers)
        text = json.loads(r.text)
        port = text['port'][0]['ifAlias']
        port_name = text['port'][0]['ifName']
        
        device_url = base_url + "/api/v0/devices/" + str(result['device_id'])
        r = requests.get(device_url, headers=headers)
        text = json.loads(r.text)
        device = text['devices'][0]['hostname']
        
        results.append({"port": port, "name": port_name, "device": device, "port_id": result['port_id'], "device_id": result['device_id']})
        
        mac = result['mac_address']
    
    return(results,mac)