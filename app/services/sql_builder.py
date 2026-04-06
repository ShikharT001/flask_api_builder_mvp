TYPE_MAP = {
    'string': {
        'mysql': 'VARCHAR(255)',
        'postgresql': 'VARCHAR(255)',
        'supabase': 'TEXT',
    },
    'int': {
        'mysql': 'INT',
        'postgresql': 'INTEGER',
        'supabase': 'INTEGER',
    },
    'float': {
        'mysql': 'DECIMAL(10,2)',
        'postgresql': 'NUMERIC(10,2)',
        'supabase': 'NUMERIC(10,2)',
    },
    'boolean': {
        'mysql': 'BOOLEAN',
        'postgresql': 'BOOLEAN',
        'supabase': 'BOOLEAN',
    },
    'date': {
        'mysql': 'DATE',
        'postgresql': 'DATE',
        'supabase': 'DATE',
    },
}


def build_schema_sql(schema):
    db_type = schema['project']['database']
    lines = []
    seen = set()
    for api in schema['apis']:
        table = api['resource_name']
        if table in seen:
            continue
        seen.add(table)
        if db_type == 'mysql':
            id_col = 'id INT AUTO_INCREMENT PRIMARY KEY'
            created_at = 'created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP'
        else:
            id_col = 'id SERIAL PRIMARY KEY'
            created_at = 'created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP'

        column_lines = [id_col]
        for field in api['fields']:
            sql_type = TYPE_MAP.get(field['type'], TYPE_MAP['string'])[db_type]
            nullable = 'NOT NULL' if field['required'] else 'NULL'
            column_lines.append(f"{field['name']} {sql_type} {nullable}")
        column_lines.append(created_at)
        body = ',\n    '.join(column_lines)
        lines.append(f"CREATE TABLE IF NOT EXISTS {table} (\n    {body}\n);")

    return '\n\n'.join(lines) + ('\n' if lines else '')
