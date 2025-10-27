import os
#import json
from awxkit.api import Api
import pynetbox

def nb_client() -> Api:
    """
    Returns API for communicating with netbox
    """
    url = os.environ.get("NETBOX_HOST", "")
    token = os.environ.get("NETBOX_TOKEN", "")
    nb = pynetbox.api(url, token=token)
    return nb
    
def netbox_redirect() -> str:
    """
    Returns url of netbox from environment vars
    """
    url = os.environ.get("NETBOX_HOST", "")
    return url
    
def netbox_get_device(nb: Api, name: str) -> dict:
    """
    Returns dict of device info from netbox
    for given device name
    """
    shorten_name = name.split('.')[0]
    device = nb.dcim.devices.get(q=shorten_name)
    return(device)
    
def get_all_vlans(nb: Api) -> dict:
    """
    Returns dict of all vlan info from netbox
    """
    vlans = nb.ipam.vlans.all()
    results = []
    for vlan in vlans:
        if vlan.site:
            site = vlan.site.name
        else:
            site = "Default"
        if vlan.prefix_count > 0:
            prefix = nb.ipam.prefixes.get(vlan_id = vlan.id)
            results.append({'netbox_id': vlan.id, 'site': site, 'vlan_id': vlan.vid, 'description': vlan.name, 'prefix': prefix.prefix})
        else:
            results.append({'netbox_id': vlan.id, 'site': site, 'vlan_id': vlan.vid, 'description': vlan.name, 'prefix': "None"})
    return(results)