import os
from flask import Flask, request, redirect, session, render_template, jsonify
from supabase_client import supabase
from flask_login import LoginManager, UserMixin, login_required, login_user, logout_user, current_user

# ---------------- Configuration ----------------
app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "")

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login" # Specify your login route
# ---------------- Routes ----------------
@app.route("/")
def index():
    if not session:
        return redirect("/login")
    return render_template("index.html")
    
@app.route("/login")
def signin_with_keycloak():
    try:
        user_data = supabase.auth.sign_in_with_oauth(
            {
                "provider": "keycloak",
                "options": {
                    "redirect_to": f"{request.host_url}callback",
                    "scopes": 'openid',
                },
            }
        )
        if user_data:
            user = User(user_data.user.id)
            login_user(user)
            return redirect(url_for("protected_route"))
    except Exception as e:
        return(f"Login failed: {e}")
    return render_template("login.html") # Create a login.html template
    #return redirect(res.url)

@app.route("/callback")
def callback():
    code = request.args.get("code")
    next = request.args.get("next", "/loggedin")

    if code:
        res = supabase.auth.exchange_code_for_session({"auth_code": code})

    return redirect(next)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/loggedin")
@login_required
def logged_in():
    user = supabase.auth.get_user()
    if user:
        return(jsonify(user.dict()))
    else:
        return"<p>You are logged in, but no debug!</p>"

# @app.route("/logout")
# def logout():
    # session["name"] = None
    # return redirect("/")    

class User(UserMixin):
    def __init__(self, id):
        self.id = id

    def get_id(self):
        return str(self.id)
    
@login_manager.user_loader
def load_user(user_id):
    # In a real application, you'd fetch user data from Supabase here
    # For simplicity, we'll just return a User object with the ID
    return User(user_id)
# ---------------- Run ----------------
if __name__ == "__main__":
    app.run(debug=True)