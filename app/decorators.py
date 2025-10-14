from simple_jwt import jwt
from functools import wraps
from typing import Union
from flask import redirect, url_for, request, session
from gotrue.errors import AuthApiError, AuthRetryableError
from gotrue.types import UserResponse
from app.supabase import get_token_by_user, supabase

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        user: Union[UserResponse, None] = None
        try:
            user = supabase.auth.get_user()
        except AuthApiError as exception:
            err = exception.to_dict()
            if err.get("message") == "Invalid Refresh Token: Already Used":
                user = None
        except AuthRetryableError:
            return redirect(url_for("service_unavailable"))
    
        if user is None:
            return redirect(url_for("auth.signin", next=request.endpoint))
    
        return f(*args, **kwargs)
    
    return decorated

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        missing_token = False
        try:
            if 'awx_token' in session:
                token = session['awx_token']
            else:
                # get AWX token for user and save it to session in the process
                token = get_token_by_user()
    
            if token is None:
                missing_token = True
        except AuthApiError:
            missing_token = True
        except AuthRetryableError:
            missing_token = True
    
        if missing_token:
            return redirect(url_for("account.home"))
    
        return f(*args, **kwargs)
    
    return decorated
    
def supa_auth_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        missing_token = False
        try:
            if 'supa_token' in session:
                token = session['supa_token']
                if jwt.is_expired(token): 
                    # token has expired, renew it
                    auth_session = supabase.auth.get_session()
                    token = auth_session.access_token
                    session['supa_token'] = token
                else:
                    token = session['supa_token']
            else:
                # get supabase token for user and save it to session in the process
                auth_session = supabase.auth.get_session()
                token = auth_session.access_token
                session['supa_token'] = token
    
            if token is None:
                missing_token = True
        except AuthApiError:
            missing_token = True
        except AuthRetryableError:
            missing_token = True
    
        if missing_token:
            return redirect(url_for("account.home"))
    
        return f(*args, **kwargs)
    
    return decorated