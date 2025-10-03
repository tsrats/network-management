import os
from flask import Blueprint, request, redirect, session, render_template, url_for#, flash
from app.supabase import supabase
from gotrue.errors import AuthApiError
from app.keycloak import keycloak_admin
# import sys

auth = Blueprint("auth", __name__, url_prefix="/auth")
supabase_key = os.environ.get("SUPABASE_KEY", "")

@auth.route("/signin/keycloak")
def signin():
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
    code = request.args.get("code")
    next = request.args.get("next", "/dashboard")
    
    if code:
        res = supabase.auth.exchange_code_for_session({"auth_code": code})
        
    claims = supabase.auth.get_claims()
    # print('std', file=sys.stdout)
    groups = keycloak_admin.get_user_groups(claims['claims']['user_metadata']['sub'])
    if groups:
        if any(group["path"] == "/systems" for group in groups):
            return redirect(next)
        else:
            supabase.auth.sign_out()
            return redirect(url_for("denied"))
    else:
        supabase.auth.sign_out()
        return redirect(url_for("denied"))
    
@auth.route("/signout", methods=["POST"])
def signout():
    try:
        supabase.auth.sign_out()
    except AuthApiError:
        None
    #return redirect(url_for("auth.signin"))
    url = f"https://oauth-staging.khoury.northeastern.edu/realms/staging/protocol/openid-connect/logout?client_id=supabase&post_logout_redirect_uri={request.host_url}"
    return redirect(url)