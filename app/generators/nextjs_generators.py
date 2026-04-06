from app.generators.base import BaseCodeGenerator
from app.generators.helpers import group_resources


def _header(db_import):
    return f"{db_import}\n\n"


def _nextjs_mongo(schema):
    resources = group_resources(schema)
    files = {
        'generated/lib/mongodb.js': "import { MongoClient } from 'mongodb';\n\nconst client = new MongoClient(process.env.MONGODB_URI);\nexport async function getDb(){ if (!client.topology?.isConnected?.()) await client.connect(); return client.db(process.env.MONGODB_DB); }\n"
    }
    for res in resources:
        lines = [
            "import { ObjectId } from 'mongodb';",
            "import { getDb } from '../../lib/mongodb';",
            '',
        ]
        for api in res['apis']:
            method = api['method']
            fname = 'GET' if method == 'GET' else method
            if method == 'POST':
                lines.append('export async function POST(request) {')
                lines.append('  const db = await getDb();')
                lines.append('  const payload = await request.json();')
                lines.append(f"  const result = await db.collection('{res['name']}').insertOne(payload);")
                lines.append("  return Response.json({ message: 'Created', id: String(result.insertedId) }, { status: 201 });")
                lines.append('}')
                lines.append('')
            elif method == 'GET' and api['operation'] == 'read_all':
                lines.append('export async function GET() {')
                lines.append('  const db = await getDb();')
                lines.append(f"  const rows = await db.collection('{res['name']}').find({{}}).toArray();")
                lines.append("  return Response.json(rows.map(x => ({ ...x, _id: String(x._id) })));")
                lines.append('}')
                lines.append('')
        files[f'generated/app/api/{res["name"]}/route.js'] = '\n'.join(lines)
        item_lines = [
            "import { ObjectId } from 'mongodb';",
            "import { getDb } from '../../../lib/mongodb';",
            '',
            'export async function GET(request, { params }) {',
            '  const db = await getDb();',
            f"  const row = await db.collection('{res['name']}').findOne({{ _id: new ObjectId(params.id) }});",
            "  if (!row) return Response.json({ error: 'Not found' }, { status: 404 });",
            "  return Response.json({ ...row, _id: String(row._id) });",
            '}',
            '',
            'export async function PUT(request, { params }) {',
            '  const db = await getDb();',
            '  const payload = await request.json();',
            f"  await db.collection('{res['name']}').updateOne({{ _id: new ObjectId(params.id) }}, {{ $set: payload }});",
            "  return Response.json({ message: 'Updated' });",
            '}',
            '',
            'export async function DELETE(request, { params }) {',
            '  const db = await getDb();',
            f"  await db.collection('{res['name']}').deleteOne({{ _id: new ObjectId(params.id) }});",
            "  return Response.json({ message: 'Deleted' });",
            '}',
        ]
        files[f'generated/app/api/{res["name"]}/[id]/route.js'] = '\n'.join(item_lines)
    return files


def _nextjs_sql(schema, db_type):
    resources = group_resources(schema)
    lib = "import mysql from 'mysql2/promise';\n\nexport async function getDb(){ return mysql.createConnection({ host: 'localhost', user: 'your_user', password: 'your_password', database: 'your_db' }); }\n" if db_type == 'mysql' else "import pkg from 'pg';\nconst { Client } = pkg;\n\nexport async function getDb(){ const client = new Client({ host: 'localhost', user: 'your_user', password: 'your_password', database: 'your_db' }); await client.connect(); return client; }\n"
    files = {'generated/lib/db.js': lib}
    for res in resources:
        fields = [f['name'] for f in res['fields']]
        cols = ', '.join(fields)
        placeholders = ', '.join(['?'] * len(fields)) if db_type == 'mysql' else ', '.join([f'${i+1}' for i in range(len(fields))])
        route_lines = ["import { getDb } from '../../lib/db';", '']
        route_lines += [
            'export async function POST(request) {',
            '  const db = await getDb();',
            '  const payload = await request.json();',
            f"  const values = [{', '.join([f'payload.{f}' for f in fields])}];",
        ]
        if db_type == 'mysql':
            route_lines.append(f"  await db.execute('INSERT INTO {res['name']} ({cols}) VALUES ({placeholders})', values);")
            route_lines.append('  await db.end();')
        else:
            route_lines.append(f"  await db.query('INSERT INTO {res['name']} ({cols}) VALUES ({placeholders})', values);")
            route_lines.append('  await db.end();')
        route_lines += ["  return Response.json({ message: 'Created' }, { status: 201 });", '}', '', 'export async function GET() {', '  const db = await getDb();']
        if db_type == 'mysql':
            route_lines += [f"  const [rows] = await db.execute('SELECT * FROM {res['name']} ORDER BY id DESC');", '  await db.end();', '  return Response.json(rows);', '}']
        else:
            route_lines += [f"  const rows = await db.query('SELECT * FROM {res['name']} ORDER BY id DESC');", '  await db.end();', '  return Response.json(rows.rows);', '}']
        files[f'generated/app/api/{res["name"]}/route.js'] = '\n'.join(route_lines)
        item_lines = ["import { getDb } from '../../../lib/db';", '', 'export async function GET(request, { params }) {', '  const db = await getDb();']
        if db_type == 'mysql':
            item_lines += [f"  const [rows] = await db.execute('SELECT * FROM {res['name']} WHERE id = ?', [params.id]);", '  await db.end();', "  if (!rows.length) return Response.json({ error: 'Not found' }, { status: 404 });", '  return Response.json(rows[0]);', '}']
        else:
            item_lines += [f"  const rows = await db.query('SELECT * FROM {res['name']} WHERE id = $1', [params.id]);", '  await db.end();', "  if (!rows.rows.length) return Response.json({ error: 'Not found' }, { status: 404 });", '  return Response.json(rows.rows[0]);', '}']
        item_lines += ['', 'export async function PUT(request, { params }) {', '  const db = await getDb();', '  const payload = await request.json();']
        update_assign = ', '.join([f"{f} = ?" if db_type == 'mysql' else f"{f} = ${i+1}" for i, f in enumerate(fields)])
        vals = ', '.join([f'payload.{f}' for f in fields])
        if db_type == 'mysql':
            item_lines += [f"  await db.execute('UPDATE {res['name']} SET {update_assign} WHERE id = ?', [{vals}, params.id]);", '  await db.end();']
        else:
            item_lines += [f"  await db.query('UPDATE {res['name']} SET {update_assign} WHERE id = ${len(fields)+1}', [{vals}, params.id]);", '  await db.end();']
        item_lines += ["  return Response.json({ message: 'Updated' });", '}', '', 'export async function DELETE(request, { params }) {', '  const db = await getDb();']
        if db_type == 'mysql':
            item_lines += [f"  await db.execute('DELETE FROM {res['name']} WHERE id = ?', [params.id]);", '  await db.end();']
        else:
            item_lines += [f"  await db.query('DELETE FROM {res['name']} WHERE id = $1', [params.id]);", '  await db.end();']
        item_lines += ["  return Response.json({ message: 'Deleted' });", '}']
        files[f'generated/app/api/{res["name"]}/[id]/route.js'] = '\n'.join(item_lines)
    return files


def _nextjs_supabase(schema):
    resources = group_resources(schema)
    files = {'generated/lib/supabase.js': "import { createClient } from '@supabase/supabase-js';\nexport const supabase = createClient(process.env.NEXT_PUBLIC_SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY);\n"}
    for res in resources:
        route_lines = ["import { supabase } from '../../lib/supabase';", '', 'export async function POST(request) {', '  const payload = await request.json();', f"  const {{ data, error }} = await supabase.from('{res['name']}').insert(payload).select();", "  if (error) return Response.json({ error: error.message }, { status: 400 });", '  return Response.json(data, { status: 201 });', '}', '', 'export async function GET() {', f"  const {{ data, error }} = await supabase.from('{res['name']}').select('*');", "  if (error) return Response.json({ error: error.message }, { status: 400 });", '  return Response.json(data);', '}']
        item_lines = ["import { supabase } from '../../../lib/supabase';", '', 'export async function GET(request, { params }) {', f"  const {{ data, error }} = await supabase.from('{res['name']}').select('*').eq('id', params.id).limit(1);", "  if (error) return Response.json({ error: error.message }, { status: 400 });", '  return Response.json(data);', '}', '', 'export async function PUT(request, { params }) {', '  const payload = await request.json();', f"  const {{ data, error }} = await supabase.from('{res['name']}').update(payload).eq('id', params.id).select();", "  if (error) return Response.json({ error: error.message }, { status: 400 });", '  return Response.json(data);', '}', '', 'export async function DELETE(request, { params }) {', f"  const {{ data, error }} = await supabase.from('{res['name']}').delete().eq('id', params.id);", "  if (error) return Response.json({ error: error.message }, { status: 400 });", '  return Response.json(data);', '}']
        files[f'generated/app/api/{res["name"]}/route.js'] = '\n'.join(route_lines)
        files[f'generated/app/api/{res["name"]}/[id]/route.js'] = '\n'.join(item_lines)
    return files


class NextJSMongoGenerator(BaseCodeGenerator):
    def generate(self, schema):
        return _nextjs_mongo(schema)


class NextJSSQLGenerator(BaseCodeGenerator):
    def generate(self, schema):
        return _nextjs_sql(schema, schema['project']['database'])


class NextJSSupabaseGenerator(BaseCodeGenerator):
    def generate(self, schema):
        return _nextjs_supabase(schema)
