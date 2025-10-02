import json
import requests
from flask import Blueprint, redirect, render_template, flash, request, session, url_for
from gotrue.errors import AuthApiError
from app.supabase import get_profile_by_user, insert_token_for_user, user_context_processor, supabase, get_token_by_user#, TokenAccess, get_token_by_user
from app.decorators import login_required

account = Blueprint("account", __name__, url_prefix="/account")
account.context_processor(user_context_processor)

@account.route("/")
@login_required
def home():
    profile = get_profile_by_user()
    token = get_token_by_user()
    token_hidden = token[:3] + "*" * len(token[3:])
    return render_template("account/index.html", profile=profile, token=token_hidden)

@account.route("/upload_token", methods=["POST"])
@login_required
def insert_token():
    data = request.form
    insert_token_for_user(data["token"])
    return redirect(url_for("account.home"))
    
@account.route("/create_token", methods=["POST"])
@login_required
def create_awx_token():
    """
    Call Ansible‑Tower’s `/api/v2/tokens/` endpoint, then persist the token in Supabase.
    Payload: { "username": "...", "password": "..." }  (AWX creds)
    """
    awx_host = os.getenv("AWX_HOST", "")
    awx_creds = request.json or {}

    # Call AWX
    resp = requests.post(
        f"{awx_host}/api/v2/tokens/",
        auth=(awx_creds["username"], awx_creds["password"]),
        headers={"Accept": "application/json"},
        verify=True,
    )
    if resp.status_code != 201:
        return jsonify({"error": resp.text}), 400

    awx_token_raw = resp.json()["key"]

    # Encrypt & upsert into Supabase
    # (We re‑use the same encryption helper as in SupabaseUser)
    current_user.awx_token = awx_token_raw
    current_user.upsert_token()

    return jsonify({"message": "AWX token stored in Supabase"})