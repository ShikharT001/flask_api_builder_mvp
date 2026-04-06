from app.generators.base import BaseCodeGenerator
from app.generators.helpers import group_resources


def _mongo_flask_code(schema):
    resources = group_resources(schema)
    lines = [
        'from flask import Blueprint, request, jsonify',
        'from pymongo import MongoClient',
        'from bson import ObjectId',
        '',
        "api_bp = Blueprint('api', __name__)",
        "client = MongoClient('mongodb://localhost:27017/')",
        f"db = client['{schema['project']['name'].lower().replace(' ', '_')}']",
        '',
    ]
    for res in resources:
        lines.append(f"{res['name']}_collection = db['{res['name']}']")
    lines.append('')
    for res in resources:
        for api in res['apis']:
            lines.append(f"@api_bp.route('{api['route']}', methods=['{api['method']}'])")
            lines.append(f"def {api['name']}(id=None):")
            op = api['operation']
            coll = f"{res['name']}_collection"
            if op == 'create':
                lines.append('    data = request.get_json(force=True) or {}')
                for field in [f for f in api['fields'] if f['required']]:
                    lines.append(f"    if '{field['name']}' not in data:")
                    lines.append(f"        return jsonify({{'error': '{field['name']} is required'}}), 400")
                lines.append(f'    result = {coll}.insert_one(data)')
                lines.append("    return jsonify({'message': 'Created', 'id': str(result.inserted_id)}), 201")
            elif op == 'read_all':
                lines.append(f"    rows = list({coll}.find())")
                lines.append("    for row in rows:")
                lines.append("        row['id'] = str(row.pop('_id'))")
                lines.append('    return jsonify(rows), 200')
            elif op == 'read_one':
                lines.append("    if not id:")
                lines.append("        return jsonify({'error': 'id is required in route'}), 400")
                lines.append(f"    row = {coll}.find_one({{'_id': ObjectId(id)}})")
                lines.append("    if not row:")
                lines.append("        return jsonify({'error': 'Not found'}), 404")
                lines.append("    row['id'] = str(row.pop('_id'))")
                lines.append('    return jsonify(row), 200')
            elif op == 'update':
                lines.append('    data = request.get_json(force=True) or {}')
                lines.append("    if not id:")
                lines.append("        return jsonify({'error': 'id is required in route'}), 400")
                lines.append(f"    {coll}.update_one({{'_id': ObjectId(id)}}, {{'$set': data}})")
                lines.append("    return jsonify({'message': 'Updated'}), 200")
            elif op == 'delete':
                lines.append("    if not id:")
                lines.append("        return jsonify({'error': 'id is required in route'}), 400")
                lines.append(f"    {coll}.delete_one({{'_id': ObjectId(id)}})")
                lines.append("    return jsonify({'message': 'Deleted'}), 200")
            else:
                lines.append("    return jsonify({'error': 'Unsupported operation'}), 400")
            lines.append('')
    lines += [
        "def register_api(app):",
        '    app.register_blueprint(api_bp)',
        '',
    ]
    return '\n'.join(lines)


def _sql_flask_code(schema, db_type):
    module = 'psycopg2' if db_type == 'postgresql' else 'mysql.connector'
    connector_comment = '# Replace with your real database connection details.'
    resources = group_resources(schema)
    lines = [
        'from flask import Blueprint, request, jsonify',
        f'import {module}',
        '',
        "api_bp = Blueprint('api', __name__)",
        connector_comment,
        '',
        'def get_connection():',
    ]
    if db_type == 'postgresql':
        lines += [
            "    return psycopg2.connect(host='localhost', dbname='your_db', user='your_user', password='your_password')",
            '',
        ]
    else:
        lines += [
            "    return mysql.connector.connect(host='localhost', database='your_db', user='your_user', password='your_password')",
            '',
        ]
    for res in resources:
        field_names = [f['name'] for f in res['fields']]
        placeholders = ', '.join(['%s'] * len(field_names)) or ''
        cols = ', '.join(field_names) or ''
        update_clause = ', '.join([f"{f}= %s" for f in field_names]) or ''
        for api in res['apis']:
            lines.append(f"@api_bp.route('{api['route']}', methods=['{api['method']}'])")
            lines.append(f"def {api['name']}(id=None):")
            op = api['operation']
            if op == 'create':
                lines.append('    data = request.get_json(force=True) or {}')
                for field in [f for f in api['fields'] if f['required']]:
                    lines.append(f"    if '{field['name']}' not in data:")
                    lines.append(f"        return jsonify({{'error': '{field['name']} is required'}}), 400")
                lines.append('    conn = get_connection()')
                lines.append('    cur = conn.cursor()')
                vals = ', '.join([f"data.get('{f}')" for f in field_names])
                lines.append(f"    cur.execute(\"INSERT INTO {res['name']} ({cols}) VALUES ({placeholders})\", ({vals},))")
                lines.append('    conn.commit()')
                lines.append('    cur.close(); conn.close()')
                lines.append("    return jsonify({'message': 'Created'}), 201")
            elif op == 'read_all':
                lines.append('    conn = get_connection()')
                lines.append('    cur = conn.cursor(dictionary=True)')
                lines.append(f"    cur.execute(\"SELECT * FROM {res['name']} ORDER BY id DESC\")")
                lines.append('    rows = cur.fetchall()')
                lines.append('    cur.close(); conn.close()')
                lines.append('    return jsonify(rows), 200')
            elif op == 'read_one':
                lines.append('    conn = get_connection()')
                lines.append('    cur = conn.cursor(dictionary=True)')
                lines.append(f"    cur.execute(\"SELECT * FROM {res['name']} WHERE id = %s\", (id,))")
                lines.append('    row = cur.fetchone()')
                lines.append('    cur.close(); conn.close()')
                lines.append("    if not row:")
                lines.append("        return jsonify({'error': 'Not found'}), 404")
                lines.append('    return jsonify(row), 200')
            elif op == 'update':
                lines.append('    data = request.get_json(force=True) or {}')
                lines.append('    conn = get_connection()')
                lines.append('    cur = conn.cursor()')
                vals = ', '.join([f"data.get('{f}')" for f in field_names])
                lines.append(f"    cur.execute(\"UPDATE {res['name']} SET {update_clause} WHERE id = %s\", ({vals}, id))")
                lines.append('    conn.commit()')
                lines.append('    cur.close(); conn.close()')
                lines.append("    return jsonify({'message': 'Updated'}), 200")
            elif op == 'delete':
                lines.append('    conn = get_connection()')
                lines.append('    cur = conn.cursor()')
                lines.append(f"    cur.execute(\"DELETE FROM {res['name']} WHERE id = %s\", (id,))")
                lines.append('    conn.commit()')
                lines.append('    cur.close(); conn.close()')
                lines.append("    return jsonify({'message': 'Deleted'}), 200")
            else:
                lines.append("    return jsonify({'error': 'Unsupported operation'}), 400")
            lines.append('')
    lines += [
        'def register_api(app):',
        '    app.register_blueprint(api_bp)',
        '',
    ]
    return '\n'.join(lines)


def _supabase_flask_code(schema):
    resources = group_resources(schema)
    lines = [
        'from flask import Blueprint, request, jsonify',
        'from supabase import create_client',
        "api_bp = Blueprint('api', __name__)",
        "supabase = create_client('SUPABASE_URL', 'SUPABASE_SERVICE_ROLE_KEY')",
        '',
    ]
    for res in resources:
        for api in res['apis']:
            table = res['name']
            lines.append(f"@api_bp.route('{api['route']}', methods=['{api['method']}'])")
            lines.append(f"def {api['name']}(id=None):")
            op = api['operation']
            if op == 'create':
                lines.append('    data = request.get_json(force=True) or {}')
                lines.append(f"    result = supabase.table('{table}').insert(data).execute()")
                lines.append('    return jsonify(result.data), 201')
            elif op == 'read_all':
                lines.append(f"    result = supabase.table('{table}').select('*').execute()")
                lines.append('    return jsonify(result.data), 200')
            elif op == 'read_one':
                lines.append(f"    result = supabase.table('{table}').select('*').eq('id', id).limit(1).execute()")
                lines.append('    return jsonify(result.data), 200')
            elif op == 'update':
                lines.append('    data = request.get_json(force=True) or {}')
                lines.append(f"    result = supabase.table('{table}').update(data).eq('id', id).execute()")
                lines.append('    return jsonify(result.data), 200')
            elif op == 'delete':
                lines.append(f"    result = supabase.table('{table}').delete().eq('id', id).execute()")
                lines.append('    return jsonify(result.data), 200')
            else:
                lines.append("    return jsonify({'error': 'Unsupported operation'}), 400")
            lines.append('')
    lines += ['def register_api(app):', '    app.register_blueprint(api_bp)', '']
    return '\n'.join(lines)


class FlaskMongoGenerator(BaseCodeGenerator):
    def generate(self, schema):
        return {
            'generated/flask_api.py': _mongo_flask_code(schema),
            'generated/README.txt': 'Register generated/flask_api.py in your Flask app and install pymongo.',
        }


class FlaskSQLGenerator(BaseCodeGenerator):
    def generate(self, schema):
        return {
            'generated/flask_api.py': _sql_flask_code(schema, schema['project']['database']),
            'generated/README.txt': 'Import the generated file and call register_api(app). Update DB connection values first.',
        }


class FlaskSupabaseGenerator(BaseCodeGenerator):
    def generate(self, schema):
        return {
            'generated/flask_api.py': _supabase_flask_code(schema),
            'generated/README.txt': 'Set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY before use.',
        }
