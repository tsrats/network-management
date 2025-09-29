import os
from flask import Flask, request, redirect, session, render_template, jsonify
from app.supabase import supabase, user_context_processor, get_profile_by_slug, get_profile_by_user
from app.decorators import login_required, profile_required
from app.auth import auth
from app.account import account
from app.keycloak import keycloak_admin

# ---------------- Configuration ----------------
app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "")
app.context_processor(user_context_processor)
app.register_blueprint(auth)
app.register_blueprint(account)

# ---------------- Routes ----------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/dashboard")
@login_required
@profile_required
def dashboard():
    #profile = get_profile_by_user()
    #profile = supabase.auth.get_user()
    claims = supabase.auth.get_claims()
    #return(jsonify(claims['claims']['user_metadata']['sub']))
    groups = keycloak_admin.get_user_groups(claims['claims']['user_metadata']['sub'])
    #return(jsonify(groups[0]['path']))
    if groups:
        if groups[0]['path'] == "/systems":
            return"<p>You are authorized!</p>"
        else:
            return"<p>You are not supposed to be here!</p>"
    else:
        return"<p>You are not supposed to be here!</p>"

# ---------------- Run ----------------
if __name__ == "__main__":
    app.run(debug=True)