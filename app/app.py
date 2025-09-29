import os
from flask import Flask, request, redirect, session, render_template, jsonify
from supabase_client import supabase

# ---------------- Configuration ----------------
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "")

# ---------------- Routes ----------------
@app.route("/")
def index():
    if not session:
        return redirect("/login")
    return render_template("index.html")
    
@app.route("/login")
def signin_with_keycloak():
    res = user_data = supabase.auth.sign_in_with_oauth(
        {
            "provider": "keycloak",
            "options": {
                "redirect_to": f"{request.host_url}callback",
                "scopes": 'openid',
            },
        }
    )
    #return render_template("login.html") # Create a login.html template
    return redirect(res.url)

@app.route("/callback")
def callback():
    code = request.args.get("code")
    next = request.args.get("next", "/loggedin")

    if code:
        res = supabase.auth.exchange_code_for_session({"auth_code": code})

    return redirect(next)

@app.route("/loggedin")
#@login_required
def logged_in():
    user = supabase.auth.get_user()
    if user:
        return(jsonify(user.dict()))
    else:
        return"<p>You are not logged in!</p>"

# ---------------- Run ----------------
if __name__ == "__main__":
    app.run(debug=True)