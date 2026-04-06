import os
from jinja2 import Environment, FileSystemLoader
from ..base_generator import BaseGenerator


class FlaskMongoDBGenerator(BaseGenerator):
    def generate(self, schema):
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
        template_dir = os.path.join(base_dir, 'templates', 'code_templates')
        env = Environment(loader=FileSystemLoader(template_dir), trim_blocks=True, lstrip_blocks=True)
        template = env.get_template('flask_mongodb_api.j2')
        return template.render(schema=schema)
