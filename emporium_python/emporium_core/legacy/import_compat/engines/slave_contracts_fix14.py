with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix BuyerStanding __init__ - prioritize camelCase over snake_case
old = """    def __init__(self, *args, **kwargs):
        field_names = ["buyerType", "reputation", "scandals", "lockedUntilWeek", "lastActiveWeek", "buyer_type", "locked_until_week", "last_active_week"]
        if args:
            for i, arg in enumerate(args):
                if i < len(field_names):
                    kwargs[field_names[i]] = arg
        converted = {}
        snake_case_keys = {k for k in kwargs if k in self._SNAKE_TO_CAMEL and k != self._SNAKE_TO_CAMEL[k]}
        camel_case_of_snake = {self._SNAKE_TO_CAMEL[k] for k in snake_case_keys}
        for k in snake_case_keys:
            converted[self._SNAKE_TO_CAMEL[k]] = kwargs[k]
        for k, v in kwargs.items():
            if k in snake_case_keys:
                continue
            if k in camel_case_of_snake:
                continue
            camel_key = self._SNAKE_TO_CAMEL.get(k, k)
            converted[camel_key] = v
        object.__setattr__(self, '__dict__', {})
        for field_name, field_value in converted.items():
            object.__setattr__(self, field_name, field_value)"""

new = """    def __init__(self, *args, **kwargs):
        field_names = ["buyerType", "reputation", "scandals", "lockedUntilWeek", "lastActiveWeek", "buyer_type", "locked_until_week", "last_active_week"]
        if args:
            for i, arg in enumerate(args):
                if i < len(field_names):
                    kwargs[field_names[i]] = arg
        converted = {}
        snake_case_keys = {k for k in kwargs if k in self._SNAKE_TO_CAMEL and k != self._SNAKE_TO_CAMEL[k]}
        camel_case_of_snake = {self._SNAKE_TO_CAMEL[k] for k in snake_case_keys}
        # First pass: handle camelCase keys (including those that are camelCase of snake_case keys)
        for k, v in kwargs.items():
            if k in snake_case_keys:
                continue
            camel_key = self._SNAKE_TO_CAMEL.get(k, k)
            converted[camel_key] = v
        # Second pass: handle snake_case keys only if camelCase equivalent not already set
        for k in snake_case_keys:
            camel_key = self._SNAKE_TO_CAMEL[k]
            if camel_key not in converted:
                converted[camel_key] = kwargs[k]
        object.__setattr__(self, '__dict__', {})
        for field_name, field_value in converted.items():
            object.__setattr__(self, field_name, field_value)"""

if old in content:
    content = content.replace(old, new)
    print('Replaced BuyerStanding __init__')
else:
    print('BuyerStanding __init__ not found')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')