SUPPORTED_STACKS = {
    'flask': {
        'mongodb': True,
        'mysql': True,
        'postgresql': True,
        'supabase': True,
    },
    'fastapi': {
        'mongodb': True,
        'mysql': True,
        'postgresql': True,
        'supabase': True,
    },
    'django': {
        'mongodb': False,
        'mysql': True,
        'postgresql': True,
        'supabase': False,
    },
    'nextjs': {
        'mongodb': True,
        'mysql': True,
        'postgresql': True,
        'supabase': True,
    },
}

SERVER_LABELS = {
    'flask': 'Flask',
    'fastapi': 'FastAPI',
    'django': 'Django',
    'nextjs': 'Next.js API',
}

DB_LABELS = {
    'mongodb': 'MongoDB',
    'mysql': 'MySQL',
    'postgresql': 'PostgreSQL',
    'supabase': 'Supabase',
}


class CapabilityService:
    @staticmethod
    def get_matrix():
        return SUPPORTED_STACKS

    @staticmethod
    def is_supported(server_type, db_type):
        return SUPPORTED_STACKS.get(server_type, {}).get(db_type, False)

    @staticmethod
    def get_servers():
        return SERVER_LABELS

    @staticmethod
    def get_databases():
        return DB_LABELS

    @staticmethod
    def sql_backed(db_type):
        return db_type in {'mysql', 'postgresql', 'supabase'}
