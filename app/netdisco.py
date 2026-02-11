import os
import requests

netdisco_url = os.environ.get("ND_URL", "")
username = os.environ.get("ND_USERNAME", "")
password = os.environ.get("ND_PASSWORD", "")

def login() -> str:
    """
    Login to netdisco using read only account from env.
    """
    r = requests.post(netdisco_url + '/login',
            auth=(username, password),
            headers={'Accept': 'application/json'})

    return(r.json()['api_key'])

def find_node_by_ip(ip: str, api_key: str = None) -> str:
    """
    Searches netdisco for the given ip and returns
    the port and device from the result.
    """
    if not api_key:
        api_key = login()
    r = requests.get(netdisco_url + '/api/v1/search/node',
            headers={'Accept': 'application/json',
                    'Authorization': api_key},
            params={'q': ip})

    if 'macs' in r.json():
        mac = r.json()['macs'][0]['mac']
        router = r.json()['macs'][0]['router_name']
        device,port,x,y = find_node_by_mac(mac, api_key)
        return(device, port, mac, router)
    else:
        return(0, "", "", "")

def find_node_by_mac(mac: str, api_key: str = None) -> str:
    """
    Searches netdisco for the given mac and returns
    the port and device from the result.
    """
    if not api_key:
        api_key = login()
    r = requests.get(netdisco_url + '/api/v1/search/node',
            headers={'Accept': 'application/json',
                    'Authorization': api_key},
            params={'q': mac})

    if 'sightings' in r.json():
        if 'ips' in r.json():
            if len(r.json()['ips']) > 0:
                ip = r.json()['ips'][0]['ip']
                router = r.json()['ips'][0]['router_name']
            else:
                ip = "Unknown"
                router = "Unknown"
        else:
            ip = "Unknown"
            router = "Unknown"
        device = r.json()['sightings'][0]['device']['name']
        port   = r.json()['sightings'][0]['port']
        return(device, port, ip, router)
    else:
        return(0, "", "", "")