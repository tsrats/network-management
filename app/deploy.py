import os
from flask import Blueprint, render_template, request, redirect, url_for#, session
from app.supabase import get_pending_changes, set_change_to_pushed, set_change_to_discarded, get_template_by_awx_id, user_context_processor, load_templates_db, get_interface_by_name, get_device_name, get_awx_template_id
from app.decorators import login_required, token_required, supa_auth_required
from app.awx import awx_redirect, api_client, get_awx_templates, push_awx_template

deploy_page = Blueprint("deploy", __name__, url_prefix="/deploy")
deploy_page.context_processor(user_context_processor)

@deploy_page.route("/")
@login_required
@token_required
@supa_auth_required
def deploy_home():
    """
    Root page for deploying changes to devices.
    """
    pending_changes = get_pending_changes()
    return render_template("deploy/index.html", pending_changes=pending_changes)
    
@deploy_page.route("/change")
@login_required
@token_required
@supa_auth_required
def deploy_change():
    """
    Individual change page for pushing change to device.
    """
    change_id = request.args.get('id')
    discard = request.args.get('discard')
    if discard:
        set_change_to_discarded(change_id)
        return(redirect(url_for("deploy.deploy_home")))
    change = get_pending_changes(change_id=change_id)[0]
    push = request.args.get('push')
    if push:
        hostname = get_device_name(change['device_id'])
        awx_template_id = get_awx_template_id(change['template_id'])
        change['change_body']['host'] = hostname
        awx_api_client = api_client()
        result = push_awx_template(awx_api_client, awx_template_id, change['change_body'])
        set_change_to_pushed(change_id)
        return(redirect(awx_redirect() + "/#/jobs/playbook/" + str(result['id'])))
    if "ifName" in change['change_body']:
        change_body = change['change_body']
        curr_if = get_interface_by_name(change['device_id'], change_body['ifName'])[0]
    change_list = []
    for key in change['change_body']:
        if key not in curr_if or curr_if[key] != change['change_body'][key]:
            change_list.append({"key": key, "change": True, "prior": curr_if[key], "new": change['change_body'][key]})
    
    return render_template("deploy/change.html", change=change, change_list=change_list)

@deploy_page.route("/templates")
@login_required
@token_required
@supa_auth_required
def show_templates():
    """
    Displays all AWX templates for project defined in ENV
    """
    template_id = request.args.get('template_id')
    if template_id:
        url = awx_redirect()
        return redirect(url + '#/templates/job_template/' + str(template_id) + '/jobs')
    api_client_connection = api_client()
    project_name = os.environ.get("AWX_PROJECT_NAME", "")
    templates = get_awx_templates(api_client_connection)
    formatted_templates = []
    for template in templates:
        imported = get_template_by_awx_id(template['id'])
        formatted_templates.append({"name": template['name'], "description": template['description'], "id": template['id'], "imported": "True" if imported else "False"})
    return(render_template("templates.html", project_name=project_name, templates=formatted_templates))
    
@deploy_page.route("/load-templates", methods=["POST"])
@login_required
@token_required
@supa_auth_required
def load_templates():
    """
    Loads templates from AWX into DB
    """
    api_client_connection = api_client()
    templates = get_awx_templates(api_client_connection)
    load_templates_db(templates)
    return(redirect(url_for("deploy.show_templates")))
    