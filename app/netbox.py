import os
#import json
import pynetbox

def nb_client():
    url = os.environ.get("NETBOX_HOST", "")
    token = os.environ.get("NETBOX_TOKEN", "")
    nb = pynetbox.api(url, token=token)
    return nb
    
def netbox_redirect():
    url = os.environ.get("NETBOX_HOST", "")
    return url
    
def netbox_get_device(nb, name):
    shorten_name = name.split('.')[0]
    device = nb.dcim.devices.get(q=shorten_name)
    return(device)
    
def get_all_vlans(nb):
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