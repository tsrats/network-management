import os
import threading
from flask import session
from awxkit import config#, utils
from awxkit.api import ApiV2, job_templates
from awxkit.api.resources import resources
from app.supabase import get_device_awx_id, set_change_status, set_change_status_anon

def awx_redirect() -> str:
    """
    Returns url of AWX from environment vars
    """
    url = os.environ.get("AWX_HOST", "")
    return (url)

def api_client() -> ApiV2:
    """
    Create an AWX API Client object using the current session token.
    
    It will attempt to get the `jwt` from the current session.
    """
    config.base_url = os.environ.get("AWX_HOST", "")
    
    access_token = session['awx_token']
    # This will set the api client to use AWX ApiV2
    awx_api_client = ApiV2()
    # This will login the client using the OAuth2 Token
    awx_api_client.connection.login(token=access_token)
    # Loads the latest available resources to the api client and it needs to be initialized
    awx_api_client.get(resources)
    
    return awx_api_client 
    
def get_me(api_client: ApiV2) -> dict:
    """
    Returns dict of current users details from AWX
    """
    me = api_client.me.get()
    me = me['results'][0]
    return(me)
    
def get_project(api_client: ApiV2) -> int:
    """
    Returns ID of project from ENV
    """
    project_name = os.environ.get("AWX_PROJECT_NAME", "")
    project_id = api_client.projects.get(name=project_name)['results'][0]['id']
    return(project_id)

def get_awx_templates(api_client: ApiV2) -> dict:
    """
    Returns dict of all templates in project from ENV
    """
    project_id = get_project(api_client)
    templates = api_client.job_templates.get(project=project_id)
    return(templates['results'])

def get_awx_device_id(api_client: ApiV2, device_name: str) -> dict:
    """
    Returns dict of given device's details from AWX
    """
    host_obj = api_client.hosts.get(name=device_name).results
    if not host_obj:
        return(0)   
    else:
        return(host_obj[0]['id'])

def get_awx_groups(api_client: ApiV2) -> dict:
    """
    Returns dict of all groups from AWX
    """
    groups = api_client.groups.get()
    return(groups)

def get_awx_device(api_client: ApiV2, id: int) -> dict:
    """
    Returns dict of given device id's details from AWX
    """
    awx_device_id = get_device_awx_id(id)
    device = api_client.hosts.get(id=awx_device_id[0]['awx_device_id'])
    print(device)
    if device['count'] == 0:
        return 0
    else:
        return(device)
        
def push_awx_template(api_client: ApiV2, template_id: int, vars: dict, change_id: int) -> int:
    """
    Runs given job template on given device with given variables.
    """
    job_template = api_client.job_templates.get(id=template_id).results[0]
    data = {"extra_vars": vars}
    launch = job_templates.JobTemplate.launch(job_template, data)
    set_change_status(change_id, "pushed")
    print("NOTICE: Starting thread to wait for job results for change ID " + str(change_id))
    args = [change_id, launch]
    thread = threading.Thread(target=wait_for_result, args=args)
    thread.start()
    return(launch['id'])

def wait_for_result(change_id: int, launch: dict) -> None:
    """
    Runs in a background thread to determine the results of the job template run.
    """
    print("NOTICE: Thread started for job results for change ID " + str(change_id))
    success = job_templates.JobTemplate.wait_until_status(launch, status='successful', timeout=1800)
    if success:
        set_change_status_anon(change_id, "confirmed")
        print("SUCCESS: Change ID " + str(change_id) + " was successful. Marked confirmed in DB.")
    else:
        print("ERROR: Change ID " + str(change_id) + " was NOT successful.")