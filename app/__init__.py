import os
from datetime import datetime
from flask import Flask, g, render_template#, jsonify, request, redirect, session
from app.supabase import user_context_processor#, supabase
from app.decorators import login_required, token_required
from app.auth import auth
from app.account import account

# ---------------- Configuration ----------------
app = Flask(__name__, template_folder="../templates", static_folder="../static")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "")
app.context_processor(user_context_processor)
app.register_blueprint(auth)
app.register_blueprint(account)

@app.context_processor
def inject_now():
    return {'now': datetime.utcnow()}
    
@app.teardown_appcontext
def close_supabase(e=None):
    g.pop("supabase", None)

# ---------------- Routes ----------------
@app.route("/")
def index():
    return render_template("index.html")

@app.route("/denied")
def denied():
    return render_template("unauthorized.html")

@app.route("/dashboard")
@login_required
@token_required
def dashboard():
    return render_template("dashboard.html")

# ---------------- Run ----------------
if __name__ == "__main__":
    app.run(debug=True)