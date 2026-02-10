import os
from flask import Blueprint, render_template, request, redirect, url_for#, session
from app.supabase import get_pending_changes, set_change_status, get_template_by_awx_id, user_context_processor, load_templates_db, get_device_name, get_awx_template_id, get_functions_using_templates, link_template_to_function, get_device_lock_status, check_if_user_can_push
from app.decorators import login_required, token_required, supa_auth_required
from app.awx import awx_redirect, api_client, get_awx_templates, push_awx_template#, wait_for_result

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
    all = request.args.get('show_all')
    if all:
        pending_changes = get_pending_changes(all=True)
        return render_template("deploy/index.html", pending_changes=pending_changes, all=True)
    else:
        pending_changes = get_pending_changes()
        return render_template("deploy/index.html", pending_changes=pending_changes, auto_refresh=True)
    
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
        set_change_status(change_id, "discarded")
        change = get_pending_changes(change_id)
        revert_url = change[0]['revert_url']
        if revert_url:
            return(redirect(url_for(revert_url, change_id=change_id)))
        return(redirect(url_for("deploy.deploy_home")))
    confirmed = request.args.get('confirmed')
    if confirmed:
        set_change_status(change_id, "confirmed")
        return(redirect(url_for("deploy.deploy_home")))
    change = get_pending_changes(change_id=change_id)[0]
    push = request.args.get('push')
    if push:
        if change['discarded']:
            return render_template("404.html")
        locked = get_device_lock_status(change['device_id'])
        if locked:
            allowed = check_if_user_can_push(change['id'])
            if not allowed:
                return render_template("403.html") 
        hostname = get_device_name(change['device_id'])
        awx_template_id = get_awx_template_id(change['template_id'])
        change['change_body']['host'] = hostname
        awx_api_client = api_client()
        job_id = push_awx_template(awx_api_client, awx_template_id, change['change_body'], change_id)
        # wait_for_result(change_id, result)
        return(redirect(awx_redirect() + "/ui_next/jobs/playbook/" + str(job_id) + "/details"))
    # Default show change info
    locked = get_device_lock_status(change['device_id'])
    if locked:
        allowed = check_if_user_can_push(change['id'])
        if not allowed:
            return render_template("deploy/change.html", change=change, locked=1)
        else:
            return render_template("deploy/change.html", change=change)
    return render_template("deploy/change.html", change=change)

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
        link_request = request.args.get('link')
        if link_request:
            awx_info = get_template_by_awx_id(template_id)
            functions = get_functions_using_templates()
            return(render_template("template-link.html", template_id=template_id, awx_info=awx_info[0], functions=functions))
        else:
            url = awx_redirect()
            return redirect(url + '#/templates/job_template/' + str(template_id) + '/jobs')
    api_client_connection = api_client()
    project_name = os.environ.get("AWX_PROJECT_NAME", "")
    templates = get_awx_templates(api_client_connection)
    formatted_templates = []
    for template in templates:
        imported = get_template_by_awx_id(template['id'])
        try: 
            if imported:
                linked_name = imported[0]['funcs_using_templates'][0]
            else: 
                linked_name = "False"
        except IndexError:
            linked_name = "False"
        formatted_templates.append({"name": template['name'], "description": template['description'], "id": template['id'], "imported": "True" if imported else "False", "linked_name": linked_name})
    return(render_template("templates.html", project_name=project_name, templates=formatted_templates))
  
@deploy_page.route("/link-template", methods=["POST"])
@login_required
@token_required
@supa_auth_required
def link_template():
    """
    Link templates from AWX to a function in DB
    """
    id = request.args.get('id')
    func = request.form.get('func', default='')
    success = link_template_to_function(id, func)
    if success:
        return(redirect(url_for("deploy.show_templates")))
    else:
        return render_template("404.html")
  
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
    