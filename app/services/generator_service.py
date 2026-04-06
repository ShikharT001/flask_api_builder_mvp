import io
import json
import zipfile
from app.services.capability_service import CapabilityService
from app.services.sql_builder import build_schema_sql
from app.generators.factory import GeneratorFactory


class GeneratorService:
    @staticmethod
    def generate_bundle(schema):
        project = schema['project']
        supported = CapabilityService.is_supported(project['server'], project['database'])
        if not supported:
            raise ValueError('This stack is not implemented for code generation yet.')

        generator = GeneratorFactory.get(project['server'], project['database'])
        files = generator.generate(schema)

        if CapabilityService.sql_backed(project['database']):
            files['schema.sql'] = build_schema_sql(schema)

        files['project_schema.json'] = json.dumps(schema, indent=2)
        return files

    @staticmethod
    def bundle_to_zip(files):
        mem = io.BytesIO()
        with zipfile.ZipFile(mem, 'w', zipfile.ZIP_DEFLATED) as zf:
            for path, content in files.items():
                zf.writestr(path, content)
        mem.seek(0)
        return mem
