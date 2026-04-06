from app.generators.base import BaseCodeGenerator
from app.generators.helpers import group_resources, safe_pascal


def _django_sql(schema):
    resources = group_resources(schema)
    model_lines = ['from django.db import models', '', '']
    view_lines = ['from django.http import JsonResponse', 'from django.views.decorators.csrf import csrf_exempt', 'from django.forms.models import model_to_dict', 'import json', 'from .models import *', '', '']
    url_lines = ['from django.urls import path', 'from . import views', '', 'urlpatterns = [']

    for res in resources:
        cls = safe_pascal(res['name'])
        model_lines.append(f'class {cls}(models.Model):')
        for field in res['fields']:
            null_flag = 'False' if field['required'] else 'True'
            blank_flag = 'False' if field['required'] else 'True'
            if field['type'] == 'int':
                ftype = 'IntegerField'
            elif field['type'] == 'float':
                ftype = 'FloatField'
            elif field['type'] == 'boolean':
                ftype = 'BooleanField'
            elif field['type'] == 'date':
                ftype = 'DateField'
            else:
                model_lines.append(f"    {field['name']} = models.CharField(max_length=255, null={null_flag}, blank={blank_flag})")
                continue
            model_lines.append(f"    {field['name']} = models.{ftype}(null={null_flag}, blank={blank_flag})")
        model_lines += ['    created_at = models.DateTimeField(auto_now_add=True)', '', '']

        for api in res['apis']:
            fn = api['name']
            route = api['route'].replace('<id>', '<int:id>')
            op = api['operation']
            view_lines.append('@csrf_exempt')
            view_lines.append(f'def {fn}(request, id=None):')
            if op == 'create':
                view_lines.append("    payload = json.loads(request.body or '{}')")
                args = ', '.join([f"{f['name']}=payload.get('{f['name']}')" for f in res['fields']])
                view_lines.append(f'    row = {cls}.objects.create({args})')
                view_lines.append("    return JsonResponse({'message': 'Created', 'id': row.id}, status=201)")
            elif op == 'read_all':
                view_lines.append(f"    rows = [model_to_dict(x) for x in {cls}.objects.all().order_by('-id')]")
                view_lines.append('    return JsonResponse(rows, safe=False)')
            elif op == 'read_one':
                view_lines.append('    try:')
                view_lines.append(f'        row = {cls}.objects.get(id=id)')
                view_lines.append(f'        return JsonResponse(model_to_dict(row))')
                view_lines.append(f'    except {cls}.DoesNotExist:')
                view_lines.append("        return JsonResponse({'error': 'Not found'}, status=404)")
            elif op == 'update':
                view_lines.append("    payload = json.loads(request.body or '{}')")
                view_lines.append('    try:')
                view_lines.append(f'        row = {cls}.objects.get(id=id)')
                for f in res['fields']:
                    view_lines.append(f"        if '{f['name']}' in payload: row.{f['name']} = payload.get('{f['name']}')")
                view_lines.append('        row.save()')
                view_lines.append("        return JsonResponse({'message': 'Updated'})")
                view_lines.append(f'    except {cls}.DoesNotExist:')
                view_lines.append("        return JsonResponse({'error': 'Not found'}, status=404)")
            elif op == 'delete':
                view_lines.append('    try:')
                view_lines.append(f'        row = {cls}.objects.get(id=id)')
                view_lines.append('        row.delete()')
                view_lines.append("        return JsonResponse({'message': 'Deleted'})")
                view_lines.append(f'    except {cls}.DoesNotExist:')
                view_lines.append("        return JsonResponse({'error': 'Not found'}, status=404)")
            view_lines += ['', '']
            url_lines.append(f"    path('{route.lstrip('/')}', views.{fn}),")

    url_lines += [']', '']
    return {
        'generated/models.py': '\n'.join(model_lines),
        'generated/views.py': '\n'.join(view_lines),
        'generated/urls.py': '\n'.join(url_lines),
    }


class DjangoSQLGenerator(BaseCodeGenerator):
    def generate(self, schema):
        files = _django_sql(schema)
        files['generated/README.txt'] = 'Add these files to a Django app, wire urls.py into your project, and review field types before running.'
        return files
