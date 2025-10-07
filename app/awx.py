import os
from awxkit import config#, utils
from awxkit.api import ApiV2#, job_templates
from awxkit.api.resources import resources
from app.supabase import get_token_by_user

# def awx_api_client():
    # # Set url and user's access token
    # config.base_url = os.environ.get("AWX_HOST", "")
    # 
    # access_token = get_token_by_user()
    # # This will set the api client to use AWX ApiV2
    # awx_api_client = ApiV2()
    # # This will login the client using the OAuth2 Token
    # awx_api_client.connection.login(token=access_token)
    # # Loads the latest available resources to the api client and it needs to be initialized
    # awx_api_client.get(resources)
    # 
    # return(awx_api_client)

def get_groups():
    config.base_url = os.environ.get("AWX_HOST", "")
    
    access_token = get_token_by_user()
    # This will set the api client to use AWX ApiV2
    awx_api_client = ApiV2()
    # This will login the client using the OAuth2 Token
    awx_api_client.connection.login(token=access_token)
    # Loads the latest available resources to the api client and it needs to be initialized
    awx_api_client.get(resources)
    groups = awx_api_client.groups.get()
    return(groups)
