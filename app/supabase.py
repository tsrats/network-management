import os
import json
import base64
import requests
import uuid
from flask import g
from werkzeug.local import LocalProxy
from supabase.client import Client, ClientOptions
from app.flask_storage import FlaskSessionStorage
from gotrue.errors import AuthApiError, AuthRetryableError
from cryptography.fernet import Fernet
from gotrue.types import User
from typing import Union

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
                    return "No AWX Token defined"   
            else:
                return "No access token found"
        else:
            return "No ID Found"   
    except (AuthApiError, AuthRetryableError):
        return "Other error occured"    

def get_profile(user_or_slug: Union[User, str]):
    # get profile and profile_info
    profile = {}
    profile_info = {}
    try:
        query = supabase.table("profiles")

        if hasattr(user_or_slug, "id"):
            query = query.select("*, profiles_info(*)").match({"id": user_or_slug.id})
        else:
            query = query.select("*, profiles_info(first_name, last_name)").match(
                {"slug": user_or_slug}
            )

        r = query.single().execute()
        profile = r.data
        if r.data["profiles_info"]:
            profile_info = r.data["profiles_info"]
    except Exception as err:
        None

    return {**profile, **profile_info}

def get_profile_by_user():
    resp = supabase.auth.get_user()
    return get_profile(resp.user)

def get_profile_by_slug(slug: str):
    return get_profile(slug)

# --------------------------------------------------------------------
#  “User” wrapper around Supabase
# --------------------------------------------------------------------
# class TokenAccess():
    # """A thin wrapper around a Supabase row for awx token."""
# 
    # def __init__(self, row: dict):
    #     self.id = row["id"]
    #     self.user_id = row["user_id"]
    #     self.awx_token_encrypted = row.get("awx_token")  # bytea column
# 
    # @property
    # def awx_token(self) -> str | None:
    #     if not self.awx_token_encrypted:
    #         return None
    #     # stored as base64 in Supabase; we convert back to bytes
    #     raw_bytes = base64.b64decode(self.awx_token_encrypted)
    #     return fernet.decrypt(raw_bytes).decode()
# 
    # @awx_token.setter
    # def awx_token(self, raw: str):
    #     enc = fernet.encrypt(raw.encode())
    #     # store as base64 string so Supabase UI can show something
    #     self.awx_token_encrypted = base64.b64encode(enc).decode()
# 
    # # ---- CRUD helpers (Supabase is *not* an ORM) ----
    # def upsert_token(self):
    #     """Push the current `awx_token_encrypted` back to Supabase."""
    #     supabase.table("awx_tokens").update(
    #         {"awx_token": self.awx_token_encrypted}
    #     ).eq("id", self.id).execute()
# 
    # @staticmethod
    # def get_by_user_id(user_id: str):
    #     """Return a SupabaseUser or None."""
    #     data = supabase.table("awx_tokens").select("*").eq("user_id", user_id).execute()
    #     rows = data.get("data", [])
    #     if not rows:
    #         return None
    #     return SupabaseUser(rows[0])
# 
    # @staticmethod
    # def create(user_id: str):
    #     """Insert a new user (used only if you don't rely on Supabase Auth)."""
    #     payload = {"user_id": user_id}
    #     res = supabase.table("awx_tokens").insert(payload).execute()
    #     return SupabaseUser(res["data"][0])
# 
# def get_token_by_user():
    # # get token from DB
    # token = {}
    # try:
    #     query = supabase.table("user_tokens")
# 
    #     if hasattr(user_id, "user_id"):
    #         query = query.select("*, profiles_info(*)").match({"user_id": user_id.id})
    #     else:
    #         query = query.select("*, profiles_info(first_name, last_name)").match(
    #             {"slug": user_or_slug}
    #         )
# 
    #     r = query.single().execute()
    #     profile = r.data
    #     if r.data["profiles_info"]:
    #         profile_info = r.data["profiles_info"]
    # except Exception as err:
    #     None
# 
    # return {**profile, **profile_info}
