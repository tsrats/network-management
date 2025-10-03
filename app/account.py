import os
#import json
#import requests
from flask import Blueprint, redirect, render_template, request, url_for#, jsonify, session, flash
#from gotrue.errors import AuthApiError
from app.supabase import insert_token_for_user, user_context_processor, supabase, get_token_by_user#, TokenAccess, get_token_by_user
from app.decorators import login_required
from app.keycloak import keycloak_admin

account = Blueprint("account", __name__, url_prefix="/account")
account.context_processor(user_context_processor)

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
        return render_template("account/index.html", name=name)
        
@account.route("/upload_token", methods=["POST"])
@login_required
def insert_token():
    data = request.form
    insert_token_for_user(data["token"])
    return redirect(url_for("account.home"))
    
# @account.route("/create_token", methods=["POST"])
# @login_required
# def create_awx_token():
    # """
    # Call Ansible‑Tower’s `/api/v2/tokens/` endpoint, then persist the token in Supabase.
    # Payload: { "username": "...", "password": "..." }  (AWX creds)
    # """
    # awx_host = os.getenv("AWX_HOST", "")
    # awx_creds = request.json or {}
# 
    # # Call AWX
    # resp = requests.post(
    #     f"{awx_host}/api/v2/tokens/",
    #     auth=(awx_creds["username"], awx_creds["password"]),
    #     headers={"Accept": "application/json"},
    #     verify=True,
    # )
    # if resp.status_code != 201:
    #     return jsonify({"error": resp.text}), 400
# 
    # awx_token_raw = resp.json()["key"]
# 
    # # Encrypt & upsert into Supabase
    # # (We re‑use the same encryption helper as in SupabaseUser)
    # current_user.awx_token = awx_token_raw
    # current_user.upsert_token()
# 
    # return jsonify({"message": "AWX token stored in Supabase"})