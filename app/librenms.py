import os
import json
import requests

def libre_redirect():
    url = os.environ.get("LIBRE_HOST", "")
    return url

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