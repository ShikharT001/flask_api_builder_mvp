from app.generators.flask_generators import FlaskMongoGenerator, FlaskSQLGenerator, FlaskSupabaseGenerator
from app.generators.fastapi_generators import FastAPIMongoGenerator, FastAPISQLGenerator, FastAPISupabaseGenerator
from app.generators.django_generators import DjangoSQLGenerator
from app.generators.nextjs_generators import NextJSMongoGenerator, NextJSSQLGenerator, NextJSSupabaseGenerator


class GeneratorFactory:
    @staticmethod
    def get(server, database):
        mapping = {
            ('flask', 'mongodb'): FlaskMongoGenerator,
            ('flask', 'mysql'): FlaskSQLGenerator,
            ('flask', 'postgresql'): FlaskSQLGenerator,
            ('flask', 'supabase'): FlaskSupabaseGenerator,
            ('fastapi', 'mongodb'): FastAPIMongoGenerator,
            ('fastapi', 'mysql'): FastAPISQLGenerator,
            ('fastapi', 'postgresql'): FastAPISQLGenerator,
            ('fastapi', 'supabase'): FastAPISupabaseGenerator,
            ('django', 'mysql'): DjangoSQLGenerator,
            ('django', 'postgresql'): DjangoSQLGenerator,
            ('nextjs', 'mongodb'): NextJSMongoGenerator,
            ('nextjs', 'mysql'): NextJSSQLGenerator,
            ('nextjs', 'postgresql'): NextJSSQLGenerator,
            ('nextjs', 'supabase'): NextJSSupabaseGenerator,
        }
        cls = mapping.get((server, database))
        if not cls:
            raise ValueError(f'No generator implemented for {server}+{database}')
        return cls()
