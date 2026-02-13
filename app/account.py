import os
import json
from flask import Blueprint, redirect, render_template, request, url_for, session, jsonify, make_response
from app.supabase import supabase, insert_token_for_user, user_context_processor, get_token_by_user#, TokenAccess, get_token_by_user
from app.decorators import login_required
from app.keycloak import keycloak_admin
from requests_oauthlib import OAuth2Session
from app.awx import api_client, get_me

account = Blueprint("account", __name__, url_prefix="/account")
account.context_processor(user_context_processor)

# OAuth2 Settings #
base_url = os.environ.get("BASE_URL", "")
awx_host = os.getenv("AWX_HOST", "")
authorization_base_url = awx_host + "/api/o/authorize/"
token_url = awx_host + "/api/o/token/"
awx_sso = awx_host + "/sso/login/oidc/"
client_id = os.getenv("AWX_CLIENT_ID", "")
client_secret = os.getenv("AWX_CLIENT_SECRET", "")
redirect_uri = os.environ.get("AWX_REDIRECT_URI", "")
###

@account.route("/")
@login_required
def home():
    """
    Base URL for account page.
    """
    api = request.args.get('api', default=0)
    token = get_token_by_user()
    claims = supabase.auth.get_claims()
    user_info = keycloak_admin.get_user(claims['claims']['user_metadata']['sub'])
    name = user_info['firstName']
    if token:
        client = api_client()
        me = get_me(client)
        me = json.loads(str(me))
        token_hidden = token[:3] + "*" * len(token[3:])
        if api:
            response_data = {
                "name": name,
                "token": token_hidden,
                "me": me
            }
            return make_response(jsonify(response_data), 200)
        else:            
            return render_template("account/index.html", name=name, token=token_hidden, me=json.dumps(me, indent=4))
    else:
        return render_template("account/index.html", name=name, awx_host=awx_sso)
    
# Copied from https://requests-oauthlib.readthedocs.io/en/latest/examples/real_world_example.html

@account.route("/create_token")
@login_required
def create_awx_token():
    """
    Route to send user to AWX token creation flow
    """
    # Step 1: User Authorization.
    # 
    # Redirect the user/resource owner to the OAuth provider (i.e. Github)
    # using an URL with a few key OAuth parameters.
    awx = OAuth2Session(client_id, redirect_uri=redirect_uri)
    authorization_url, state = awx.authorization_url(authorization_base_url)
    
    # State is used to prevent CSRF, keep this for later.
    session['oauth_state'] = state
    return redirect(authorization_url)
    
# Step 2: User authorization, this happens on the provider.
    
@account.route("/callback", methods=["GET"])
def awx_callback():
    """
    Route for call back from AWX in oauth flow
    """
    # Step 3: Retrieving an access token.
    # 
    # The user has been redirected back from the provider to your registered
    # callback URL. With this redirection comes an authorization code included
    # in the redirect URL. We will use that to obtain an access token.
    path = request.full_path # gather the code and state from the response
    response_url = base_url + path # make a url based on the app actual url and not what its running on
    awx = OAuth2Session(client_id, redirect_uri=redirect_uri, state=session['oauth_state'])
    response = awx.fetch_token(token_url, client_secret=client_secret,
        authorization_response=response_url)
    # At this point you can fetch protected resources but lets save
    # the token and show how this is done from a persisted token
    # in /profile.
    insert_token_for_user(response['access_token'],response['refresh_token'])
    return redirect(url_for('account.home'))
