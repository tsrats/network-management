import os
from flask import Blueprint, request, redirect, url_for#, session, render_template, flash
from app.supabase import supabase
from gotrue.errors import AuthApiError
from app.keycloak import keycloak_admin

auth = Blueprint("auth", __name__, url_prefix="/auth")
supabase_key = os.environ.get("SUPABASE_KEY", "")

def validate_user(search_group: str) -> bool:
    """
    Searchs Keycloak to see if current user is in requested
    group. Returns Boolean of search result.
    """
    claims = supabase.auth.get_claims()
    groups = keycloak_admin.get_user_groups(claims['claims']['user_metadata']['sub'])
    if groups:
        if any(group["path"] in search_group for group in groups):
            return 1
        else:
            return 0
    else:
        return 0

@auth.route("/signin/keycloak")
def signin():
    """
    URL to intiate signin flow via supabase
    """
    redir_url = os.environ.get("REDIR_URL", f"{request.host_url}auth/callback")
    res = supabase.auth.sign_in_with_oauth(
        {
            "provider": "keycloak",
            "options": {
                "redirect_to": redir_url,
                "scopes": 'openid',
            },
        }
    )
    return redirect(res.url)

@auth.route("/callback")
def callback():
    """
    Redirect URL configured in keycloak to complete flow
    """
    code = request.args.get("code")
    next = request.args.get("next", "/devices")
    
    if code:
        res = supabase.auth.exchange_code_for_session({"auth_code": code})
    
    allowed_groups = os.environ.get("ALLOWED_GROUPS", "")
    allowed = validate_user(allowed_groups)
    if allowed:
        return redirect(next)
    else:
        supabase.auth.sign_out()
        return redirect(url_for("denied"))

@auth.route("/signout", methods=["POST"])
def signout():
    """
    URL to intiate signout flow via keycloak
    """
    try:
        supabase.auth.sign_out()
    except AuthApiError:
        None
    keycloak_url = os.environ.get("KC_URL", "")
    keycloak_url = keycloak_url.removesuffix('/auth') # remove auth from url if its present
    realm_name = os.environ.get("KC_REALM", "")
    client_id = os.environ.get("SUPABASE_KC_CLIENT_ID", "")
    url = keycloak_url + '/realms/' + realm_name + '/protocol/openid-connect/logout?client_id=' + client_id + '&post_logout_redirect_uri=' + request.host_url
    return redirect(url)