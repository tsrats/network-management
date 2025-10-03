import os
#import json
import base64
# import requests
import uuid
from flask import g
from werkzeug.local import LocalProxy
from supabase.client import Client, ClientOptions
from app.flask_storage import FlaskSessionStorage
from gotrue.errors import AuthApiError, AuthRetryableError
from cryptography.fernet import Fernet
# from gotrue.types import User
# from typing import Union

url = os.environ.get("SUPABASE_URL", "")
key = os.environ.get("SUPABASE_KEY", "")
app_name = os.environ.get("APP_NAME", "Network Management")

# FERNET (used to encrypt the AWX token before persisting)
FERNET_KEY = os.getenv("FERNET_KEY", "")
fernet = Fernet(FERNET_KEY)

def get_supabase() -> Client:
    if "supabase" not in g:
        g.supabase = Client(
            url,
            key,
            options=ClientOptions(
                storage=FlaskSessionStorage(),
                flow_type="pkce"
            ),
        )
    return g.supabase

supabase: Client = LocalProxy(get_supabase)

def user_context_processor():
    try:
        resp = supabase.auth.get_user()
        user = resp.user if resp is not None else None
        return dict(user=user, app_name=app_name)
    except (AuthApiError, AuthRetryableError):
        return dict(user=None, app_name=app_name)
        
def insert_token_for_user(token):
    try:
        resp = supabase.auth.get_user()
        user = resp.user if resp is not None else None
        id = user.id if user is not None else None
        
        enc = fernet.encrypt(token.encode())
        awx_token = base64.b64encode(enc).decode()
        if id:
            session = supabase.auth.get_session()
            token = session.access_token
            if token:
                supabase.postgrest.auth(token=token)
                response = (
                    supabase.table("awx_tokens")
                    .upsert({"awx_token": awx_token, "user_id": id})
                    .execute()
                )
                resp = response.data
                if resp:
                    return "Token saved"
                else:
                    return "Token save failed"   
            else:
                return "No access token found"
        else:
            return "No ID Found"   
    except (AuthApiError, AuthRetryableError):
        return "Other error occured"    

def get_token_by_user():
    try:
        resp = supabase.auth.get_user()
        user = resp.user if resp is not None else None
        id = user.id if user is not None else None
        
        if id:
            session = supabase.auth.get_session()
            token = session.access_token
            if token:
                id = uuid.UUID(id)
                supabase.postgrest.auth(token=token)
                response = (
                    supabase.table("awx_tokens")
                    .select("*")
                    .match({"user_id": id})
                    .execute()
                )
                resp = response.data
                if resp:
                    result = resp[0]["awx_token"]
                    raw = base64.b64decode(result)
                    token = fernet.decrypt(raw).decode()
                    return(token)
                else:
                    return None  
            else:
                return "No access token found"
        else:
            return "No ID Found"   
    except (AuthApiError, AuthRetryableError):
        return "Other error occured"    