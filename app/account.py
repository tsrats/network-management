from flask import Blueprint, redirect, render_template, flash, request, session, url_for
from gotrue.errors import AuthApiError
from app.supabase import get_profile_by_user, user_context_processor, supabase
from app.decorators import login_required, profile_required

account = Blueprint("account", __name__, url_prefix="/account")
account.context_processor(user_context_processor)

@account.route("/")
@login_required
@profile_required
def home():
    profile = get_profile_by_user()
    return render_template("account/index.html", profile=profile)