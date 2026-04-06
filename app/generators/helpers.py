from collections import OrderedDict


def group_resources(schema):
    grouped = OrderedDict()
    for api in schema['apis']:
        key = api['resource_name']
        if key not in grouped:
            grouped[key] = {'name': key, 'fields': [], 'apis': []}
        grouped[key]['apis'].append(api)
        seen = {f['name'] for f in grouped[key]['fields']}
        for field in api['fields']:
            if field['name'] not in seen:
                grouped[key]['fields'].append(field)
                seen.add(field['name'])
    return list(grouped.values())


def safe_pascal(name):
    return ''.join(part.capitalize() for part in name.replace('-', '_').split('_') if part) or 'Item'
