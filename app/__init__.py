import os
from flask import Flask, request, redirect, session, render_template, jsonify
from app.supabase import supabase, user_context_processor, get_profile_by_slug, get_profile_by_user
from app.decorators import login_required, profile_required
from app.auth import auth
from app.account import account

# ---------------- Configuration ----------------
app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "")
app.context_processor(user_context_processor)
app.register_blueprint(auth)
app.register_blueprint(account)

# ---------------- Routes ----------------
@app.route("/")
def index():
    if not session:
        return redirect("/login")
    return render_template("index.html")


@app.route("/dashboard")
@login_required
@profile_required
def dashboard():
    user = supabase.auth.get_user()
    if user:
        return(jsonify(user.dict()))
    else:
        return"<p>You are not logged in!</p>"

# ---------------- Run ----------------
if __name__ == "__main__":
    app.run(debug=True)