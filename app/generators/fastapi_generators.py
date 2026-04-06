from app.generators.base import BaseCodeGenerator
from app.generators.helpers import group_resources


def _fastapi_mongo(schema):
    resources = group_resources(schema)
    lines = [
        'from fastapi import FastAPI, HTTPException',
        'from pymongo import MongoClient',
        'from bson import ObjectId',
        '',
        'app = FastAPI()',
        "client = MongoClient('mongodb://localhost:27017/')",
        f"db = client['{schema['project']['name'].lower().replace(' ', '_')}']",
        '',
    ]
    for res in resources:
        lines.append(f"{res['name']}_collection = db['{res['name']}']")
    lines.append('')
    for res in resources:
        coll = f"{res['name']}_collection"
        for api in res['apis']:
            lines.append(f"@app.{api['method'].lower()}('{api['route']}')")
            if api['operation'] in {'create', 'update'}:
                lines.append(f"async def {api['name']}(payload: dict, id: str = None):")
            else:
                lines.append(f"async def {api['name']}(id: str = None):")
            op = api['operation']
            if op == 'create':
                for field in [f for f in api['fields'] if f['required']]:
                    lines.append(f"    if '{field['name']}' not in payload:")
                    lines.append(f"        raise HTTPException(status_code=400, detail='{field['name']} is required')")
                lines.append(f'    result = {coll}.insert_one(payload)')
                lines.append("    return {'message': 'Created', 'id': str(result.inserted_id)}")
            elif op == 'read_all':
                lines.append(f"    rows = list({coll}.find())")
                lines.append("    for row in rows:")
                lines.append("        row['id'] = str(row.pop('_id'))")
                lines.append('    return rows')
            elif op == 'read_one':
                lines.append(f"    row = {coll}.find_one({{'_id': ObjectId(id)}})")
                lines.append('    if not row:')
                lines.append("        raise HTTPException(status_code=404, detail='Not found')")
                lines.append("    row['id'] = str(row.pop('_id'))")
                lines.append('    return row')
            elif op == 'update':
                lines.append(f"    {coll}.update_one({{'_id': ObjectId(id)}}, {{'$set': payload}})")
                lines.append("    return {'message': 'Updated'}")
            elif op == 'delete':
                lines.append(f"    {coll}.delete_one({{'_id': ObjectId(id)}})")
                lines.append("    return {'message': 'Deleted'}")
            lines.append('')
    return '\n'.join(lines)


def _fastapi_sql(schema, db_type):
    import_line = 'import psycopg2' if db_type == 'postgresql' else 'import mysql.connector'
    resources = group_resources(schema)
    lines = [
        'from fastapi import FastAPI, HTTPException',
        import_line,
        '',
        'app = FastAPI()',
        '',
        'def get_connection():',
    ]
    if db_type == 'postgresql':
        lines.append("    return psycopg2.connect(host='localhost', dbname='your_db', user='your_user', password='your_password')")
    else:
        lines.append("    return mysql.connector.connect(host='localhost', database='your_db', user='your_user', password='your_password')")
    lines.append('')
    for res in resources:
        fields = [f['name'] for f in res['fields']]
        cols = ', '.join(fields)
        placeholders = ', '.join(['%s'] * len(fields))
        update_clause = ', '.join([f"{f}=%s" for f in fields])
        for api in res['apis']:
            lines.append(f"@app.{api['method'].lower()}('{api['route']}')")
            if api['operation'] in {'create', 'update'}:
                lines.append(f"async def {api['name']}(payload: dict, id: int = None):")
            else:
                lines.append(f"async def {api['name']}(id: int = None):")
            op = api['operation']
            if op == 'create':
                for field in [f for f in api['fields'] if f['required']]:
                    lines.append(f"    if '{field['name']}' not in payload:")
                    lines.append(f"        raise HTTPException(status_code=400, detail='{field['name']} is required')")
                vals = ', '.join([f"payload.get('{f}')" for f in fields])
                lines.append('    conn = get_connection()')
                lines.append('    cur = conn.cursor()')
                lines.append(f"    cur.execute(\"INSERT INTO {res['name']} ({cols}) VALUES ({placeholders})\", ({vals},))")
                lines.append('    conn.commit()')
                lines.append('    cur.close(); conn.close()')
                lines.append("    return {'message': 'Created'}")
            elif op == 'read_all':
                lines.append('    conn = get_connection()')
                lines.append('    cur = conn.cursor(dictionary=True)')
                lines.append(f"    cur.execute(\"SELECT * FROM {res['name']} ORDER BY id DESC\")")
                lines.append('    rows = cur.fetchall()')
                lines.append('    cur.close(); conn.close()')
                lines.append('    return rows')
            elif op == 'read_one':
                lines.append('    conn = get_connection()')
                lines.append('    cur = conn.cursor(dictionary=True)')
                lines.append(f"    cur.execute(\"SELECT * FROM {res['name']} WHERE id = %s\", (id,))")
                lines.append('    row = cur.fetchone()')
                lines.append('    cur.close(); conn.close()')
                lines.append('    if not row:')
                lines.append("        raise HTTPException(status_code=404, detail='Not found')")
                lines.append('    return row')
            elif op == 'update':
                vals = ', '.join([f"payload.get('{f}')" for f in fields])
                lines.append('    conn = get_connection()')
                lines.append('    cur = conn.cursor()')
                lines.append(f"    cur.execute(\"UPDATE {res['name']} SET {update_clause} WHERE id = %s\", ({vals}, id))")
                lines.append('    conn.commit()')
                lines.append('    cur.close(); conn.close()')
                lines.append("    return {'message': 'Updated'}")
            elif op == 'delete':
                lines.append('    conn = get_connection()')
                lines.append('    cur = conn.cursor()')
                lines.append(f"    cur.execute(\"DELETE FROM {res['name']} WHERE id = %s\", (id,))")
                lines.append('    conn.commit()')
                lines.append('    cur.close(); conn.close()')
                lines.append("    return {'message': 'Deleted'}")
            lines.append('')
    return '\n'.join(lines)


def _fastapi_supabase(schema):
    resources = group_resources(schema)
    lines = [
        'from fastapi import FastAPI',
        'from supabase import create_client',
        '',
        'app = FastAPI()',
        "supabase = create_client('SUPABASE_URL', 'SUPABASE_SERVICE_ROLE_KEY')",
        '',
    ]
    for res in resources:
        for api in res['apis']:
            lines.append(f"@app.{api['method'].lower()}('{api['route']}')")
            if api['operation'] in {'create', 'update'}:
                lines.append(f"async def {api['name']}(payload: dict, id: int = None):")
            else:
                lines.append(f"async def {api['name']}(id: int = None):")
            table = res['name']
            op = api['operation']
            if op == 'create':
                lines.append(f"    return supabase.table('{table}').insert(payload).execute().data")
            elif op == 'read_all':
                lines.append(f"    return supabase.table('{table}').select('*').execute().data")
            elif op == 'read_one':
                lines.append(f"    return supabase.table('{table}').select('*').eq('id', id).limit(1).execute().data")
            elif op == 'update':
                lines.append(f"    return supabase.table('{table}').update(payload).eq('id', id).execute().data")
            elif op == 'delete':
                lines.append(f"    return supabase.table('{table}').delete().eq('id', id).execute().data")
            lines.append('')
    return '\n'.join(lines)


class FastAPIMongoGenerator(BaseCodeGenerator):
    def generate(self, schema):
        return {'generated/main.py': _fastapi_mongo(schema)}


class FastAPISQLGenerator(BaseCodeGenerator):
    def generate(self, schema):
        return {'generated/main.py': _fastapi_sql(schema, schema['project']['database'])}


class FastAPISupabaseGenerator(BaseCodeGenerator):
    def generate(self, schema):
        return {'generated/main.py': _fastapi_supabase(schema)}
