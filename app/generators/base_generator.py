class BaseGenerator:
    def generate(self, schema):
        raise NotImplementedError('Subclasses must implement generate(schema).')
