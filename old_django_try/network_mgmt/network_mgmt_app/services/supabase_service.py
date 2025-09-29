from supabase import create_client, Client
from django.conf import settings

def get_supabase_client() -> Client:
    return create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)

def fetch_todos():
    supabase = get_supabase_client()
    response = supabase.table('network_mgmt_app_todo').select("*").execute()
    return response.data
    
def social_login():
    supabase = get_supabase_client()
    res = supabase.auth.sign_in_with_oauth(
        {
            "provider": "keycloak",
            "options": {
                "redirect_to": f"{request.host_url}callback"
            },
        }
    )
    return redirect(res.url)