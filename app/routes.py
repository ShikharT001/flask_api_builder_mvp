from flask import Blueprint, render_template, request, redirect, url_for, flash, send_file, jsonify
from app.services.project_service import ProjectService
from app.services.api_service import APIService
from app.services.capability_service import CapabilityService
from app.services.generator_service import GeneratorService
import json

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    projects = ProjectService.get_all_projects()
    return render_template(
        'index.html',
        projects=projects,
        matrix=CapabilityService.get_matrix(),
        servers=CapabilityService.get_servers(),
        databases=CapabilityService.get_databases(),
        capability_service=CapabilityService,
    )


@main_bp.route('/projects/new', methods=['GET', 'POST'])
def create_project():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        server_type = request.form.get('server_type', '').strip()
        db_type = request.form.get('db_type', '').strip()
        if not name:
            flash('Project name is required.', 'error')
            return redirect(url_for('main.create_project'))
        project_id = ProjectService.create_project(name, server_type, db_type)
        flash('Project created.', 'success')
        return redirect(url_for('main.manage_project', project_id=project_id))
    return render_template(
        'create_project.html',
        matrix=CapabilityService.get_matrix(),
        servers=CapabilityService.get_servers(),
        databases=CapabilityService.get_databases(),
        capability_service=CapabilityService,
    )


@main_bp.route('/projects/<int:project_id>')
def manage_project(project_id):
    project = ProjectService.get_project(project_id)
    if not project:
        flash('Project not found.', 'error')
        return redirect(url_for('main.index'))
    apis = APIService.get_project_apis(project_id)
    supported = CapabilityService.is_supported(project['server_type'], project['db_type'])
    return render_template(
        'manage_project.html',
        project=project,
        apis=apis,
        supported=supported,
        capability_service=CapabilityService,
    )


@main_bp.route('/projects/<int:project_id>/delete', methods=['POST'])
def delete_project(project_id):
    project = ProjectService.get_project(project_id)
    if not project:
        flash('Project not found.', 'error')
        return redirect(url_for('main.index'))
    ProjectService.delete_project(project_id)
    flash('Project deleted successfully.', 'success')
    return redirect(url_for('main.index'))


@main_bp.route('/projects/<int:project_id>/apis/new', methods=['GET', 'POST'])
def create_api(project_id):
    project = ProjectService.get_project(project_id)
    if not project:
        flash('Project not found.', 'error')
        return redirect(url_for('main.index'))
    if request.method == 'POST':
        try:
            APIService.create_api(project_id, request.form)
            flash('API definition added.', 'success')
            return redirect(url_for('main.manage_project', project_id=project_id))
        except ValueError as exc:
            flash(str(exc), 'error')
            return redirect(url_for('main.create_api', project_id=project_id))
    return render_template('create_api.html', project=project)


@main_bp.route('/projects/<int:project_id>/schema.json')
def export_schema(project_id):
    schema = ProjectService.build_project_schema(project_id)
    if not schema:
        flash('Project not found.', 'error')
        return redirect(url_for('main.index'))
    return jsonify(schema)


@main_bp.route('/projects/<int:project_id>/generate')
def generate_bundle(project_id):
    schema = ProjectService.build_project_schema(project_id)
    if not schema:
        flash('Project not found.', 'error')
        return redirect(url_for('main.index'))
    try:
        files = GeneratorService.generate_bundle(schema)
        archive = GeneratorService.bundle_to_zip(files)
        project_name = schema['project']['name'].lower().replace(' ', '_')
        return send_file(
            archive,
            as_attachment=True,
            download_name=f'{project_name}_{schema["project"]["server"]}_{schema["project"]["database"]}_bundle.zip',
            mimetype='application/zip',
        )
    except ValueError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('main.manage_project', project_id=project_id))


@main_bp.route('/projects/<int:project_id>/code')
def show_code(project_id):
    project = ProjectService.get_project(project_id)
    if not project:
        flash('Project not found.', 'error')
        return redirect(url_for('main.index'))

    schema = ProjectService.build_project_schema(project_id)
    if not schema:
        flash('Project not found.', 'error')
        return redirect(url_for('main.index'))

    try:
        files = GeneratorService.generate_bundle(schema)
    except ValueError as exc:
        flash(str(exc), 'error')
        return redirect(url_for('main.manage_project', project_id=project_id))

    file_items = [
        {'name': path, 'content': content}
        for path, content in sorted(files.items())
    ]
    return render_template(
        'generate_code.html',
        project=project,
        file_items=file_items,
        supported=CapabilityService.is_supported(project['server_type'], project['db_type']),
        capability_service=CapabilityService,
    )
