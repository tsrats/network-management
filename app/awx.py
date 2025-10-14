import os
from flask import session
from awxkit import config#, utils
from awxkit.api import ApiV2#, job_templates
from awxkit.api.resources import resources

def api_client():
    config.base_url = os.environ.get("AWX_HOST", "")
    
    access_token = session['awx_token']
    # This will set the api client to use AWX ApiV2
    awx_api_client = ApiV2()
    # This will login the client using the OAuth2 Token
    awx_api_client.connection.login(token=access_token)
    # Loads the latest available resources to the api client and it needs to be initialized
    awx_api_client.get(resources)
    
    return awx_api_client 
    
def get_me(api_client):
    me = api_client.me.get()
    me = me['results'][0]
    return(me)

def get_awx_groups(api_client):
    groups = api_client.groups.get()
    return(groups)

def get_awx_device(api_client, id):
    device = api_client.hosts.get(id=id)
    return(device)