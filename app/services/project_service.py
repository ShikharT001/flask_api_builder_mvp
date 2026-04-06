from app.db import get_connection
from app.services.capability_service import CapabilityService


class ProjectService:
    @staticmethod
    def create_project(name, server_type, db_type):
        with get_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                'INSERT INTO projects (name, server_type, db_type) VALUES (?, ?, ?)',
                (name.strip(), server_type, db_type),
            )
            conn.commit()
            return cur.lastrowid

    @staticmethod
    def get_all_projects():
        with get_connection() as conn:
            return conn.execute('SELECT * FROM projects ORDER BY id DESC').fetchall()

    @staticmethod
    def get_project(project_id):
        with get_connection() as conn:
            return conn.execute('SELECT * FROM projects WHERE id = ?', (project_id,)).fetchone()

    @staticmethod
    def build_project_schema(project_id):
        project = ProjectService.get_project(project_id)
        if not project:
            return None
        with get_connection() as conn:
            apis = conn.execute(
                'SELECT * FROM apis WHERE project_id = ? ORDER BY id ASC',
                (project_id,),
            ).fetchall()
            api_items = []
            for api in apis:
                fields = conn.execute(
                    'SELECT field_name, field_type, required FROM api_fields WHERE api_id = ? ORDER BY id ASC',
                    (api['id'],),
                ).fetchall()
                api_items.append({
                    'id': api['id'],
                    'name': api['name'],
                    'route': api['route'],
                    'method': api['method'],
                    'operation': api['operation'],
                    'resource_name': api['resource_name'],
                    'fields': [
                        {
                            'name': f['field_name'],
                            'type': f['field_type'],
                            'required': bool(f['required']),
                        }
                        for f in fields
                    ],
                })

        return {
            'project': {
                'id': project['id'],
                'name': project['name'],
                'server': project['server_type'],
                'database': project['db_type'],
                'server_supported': CapabilityService.is_supported(project['server_type'], project['db_type']),
            },
            'apis': api_items,
        }

    @staticmethod
    def delete_project(project_id):
        with get_connection() as conn:
            cur = conn.cursor()
            # Delete api_fields first
            cur.execute('DELETE FROM api_fields WHERE api_id IN (SELECT id FROM apis WHERE project_id = ?)', (project_id,))
            # Delete apis
            cur.execute('DELETE FROM apis WHERE project_id = ?', (project_id,))
            # Delete project
            cur.execute('DELETE FROM projects WHERE id = ?', (project_id,))
            conn.commit()
            return cur.rowcount > 0  # Returns True if at least one row was deleted
