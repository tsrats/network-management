from django.shortcuts import render
from .services.supabase_service import fetch_todos, social_login

def todo_list(request):
    todos = fetch_todos()
    return render(request, 'network_mgmt_app/todo_list.html', {'todos': todos})
    
def login(res):
    auth = social_login()
    return auth