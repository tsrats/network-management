import os
#import json
#from awxkit import client
#from oauthlib import oauth2
#import requests
from flask import Blueprint, redirect, render_template, request, url_for, session#, jsonify, flash
#from gotrue.errors import AuthApiError
from app.supabase import insert_token_for_user, user_context_processor, supabase, get_token_by_user#, TokenAccess, get_token_by_user
from app.decorators import login_required
from app.keycloak import keycloak_admin
from requests_oauthlib import OAuth2Session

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
    token = get_token_by_user()
    claims = supabase.auth.get_claims()
    user_info = keycloak_admin.get_user(claims['claims']['user_metadata']['sub'])
    name = user_info['firstName']
    if token:
        token_hidden = token[:3] + "*" * len(token[3:])
        return render_template("account/index.html", name=name, token=token_hidden)
    else:
        return render_template("account/index.html", name=name, awx_host=awx_sso)
        
# @account.route("/upload_token", methods=["POST"])
# @login_required
# def insert_token():
    # data = request.form
    # insert_token_for_user(data["token"])
    # return redirect(url_for("account.home"))
    
# Copied from https://requests-oauthlib.readthedocs.io/en/latest/examples/real_world_example.html

@account.route("/create_token")
@login_required
def create_awx_token():
    """Step 1: User Authorization.
    
    Redirect the user/resource owner to the OAuth provider (i.e. Github)
    using an URL with a few key OAuth parameters.
    """
    awx = OAuth2Session(client_id, redirect_uri=redirect_uri)
    authorization_url, state = awx.authorization_url(authorization_base_url)
    
    # State is used to prevent CSRF, keep this for later.
    session['oauth_state'] = state
    return redirect(authorization_url)
    
# Step 2: User authorization, this happens on the provider.
    
@account.route("/callback", methods=["GET"])
def awx_callback():
    """ Step 3: Retrieving an access token.
    
    The user has been redirected back from the provider to your registered
    callback URL. With this redirection comes an authorization code included
    in the redirect URL. We will use that to obtain an access token.
    """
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
