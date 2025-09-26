from flask_login import LoginManager, UserMixin, login_required, login_user, logout_user, current_user

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login" # Specify your login route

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
