import re
from app.db import get_connection

SAFE_NAME_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')


class APIService:
    @staticmethod
    def create_api(project_id, form):
        api_name = form.get('name', '').strip()
        route = form.get('route', '').strip()
        method = form.get('method', '').strip().upper()
        operation = form.get('operation', '').strip()
        resource_name = form.get('resource_name', '').strip()

        if not SAFE_NAME_RE.match(api_name):
            raise ValueError('API name must be a valid code-safe identifier, for example create_contact.')
        if not SAFE_NAME_RE.match(resource_name):
            raise ValueError('Resource name must be code-safe, for example contacts.')
        if not route.startswith('/'):
            raise ValueError('Route must start with /.')

        field_names = form.getlist('field_name[]')
        field_types = form.getlist('field_type[]')
        field_required = set(form.getlist('field_required[]'))

        cleaned_fields = []
        for index, raw_name in enumerate(field_names):
            field_name = raw_name.strip()
            if not field_name:
                continue
            if not SAFE_NAME_RE.match(field_name):
                raise ValueError(f'Field name "{field_name}" is invalid. Use keys like name, email, phone.')
            cleaned_fields.append({
                'field_name': field_name,
                'field_type': field_types[index].strip() if index < len(field_types) else 'string',
                'required': 1 if str(index) in field_required else 0,
            })

        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                '''
                INSERT INTO apis (project_id, name, route, method, operation, resource_name)
                VALUES (?, ?, ?, ?, ?, ?)
                ''',
                (project_id, api_name, route, method, operation, resource_name),
            )
            api_id = cur.lastrowid
            for field in cleaned_fields:
                cur.execute(
                    '''
                    INSERT INTO api_fields (api_id, field_name, field_type, required)
                    VALUES (?, ?, ?, ?)
                    ''',
                    (api_id, field['field_name'], field['field_type'], field['required']),
                )
            conn.commit()
            return api_id

    @staticmethod
    def get_project_apis(project_id):
        with get_connection() as conn:
            apis = conn.execute(
                'SELECT * FROM apis WHERE project_id = ? ORDER BY id ASC',
                (project_id,),
            ).fetchall()
            items = []
            for api in apis:
                fields = conn.execute(
                    'SELECT * FROM api_fields WHERE api_id = ? ORDER BY id ASC',
                    (api['id'],),
                ).fetchall()
                items.append({'api': api, 'fields': fields})
            return items
