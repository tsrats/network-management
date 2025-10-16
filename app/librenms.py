import os
import json
import requests

def get_port_by_mac(mac):
    base_url = os.environ.get("LIBRE_HOST", "")
    token = os.environ.get("LIBRE_TOKEN", "")
    
    headers = {"X-Auth-Token": token}
    url = base_url + "/resources/fdb/" + mac.replace(":","")
    r = requests.get(url, headers=headers)
    text = json.loads(r.text)
    if text['status'] != "ok":
        return(0)
        
    results = []
    
    for result in text['ports_fdb']:
        port_url = base_url + "/ports/" + str(result['port_id'])
        r = requests.get(port_url, headers=headers)
        text = json.loads(r.text)
        port = text['port'][0]['ifAlias']
        port_name = text['port'][0]['ifName']
        
        device_url = base_url + "/devices/" + str(result['device_id'])
        r = requests.get(device_url, headers=headers)
        text = json.loads(r.text)
        device = text['devices'][0]['hostname']

        results.append({"port": port, "name": port_name, "device": device})
    
    return(results)
    
def get_port_by_ip(ip):
    base_url = os.environ.get("LIBRE_HOST", "")
    token = os.environ.get("LIBRE_TOKEN", "")
    
    headers = {"X-Auth-Token": token}
    url = base_url + "/resources/ip/arp/" + ip
    r = requests.get(url, headers=headers)
    text = json.loads(r.text)
    if not text['arp']:
        return(0, 0)

    results = []
    
    for result in text['arp']:
        port_url = base_url + "/ports/" + str(result['port_id'])
        r = requests.get(port_url, headers=headers)
        text = json.loads(r.text)
        port = text['port'][0]['ifAlias']
        port_name = text['port'][0]['ifName']
        
        device_url = base_url + "/devices/" + str(result['device_id'])
        r = requests.get(device_url, headers=headers)
        text = json.loads(r.text)
        device = text['devices'][0]['hostname']
        
        results.append({"port": port, "name": port_name, "device": device})
        
        mac = result['mac_address']
    
    return(results,mac)