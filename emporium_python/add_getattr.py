#!/usr/bin/env python3
"""Add __getattr__ to all engine modules for snake_case compatibility."""

modules = [
    'administrator', 'auction_house', 'capture_ops', 'caravan_raids', 'chief_doctor',
    'correction', 'expansion_events', 'game_engine', 'meta_progress', 'prisoner_narrative',
    'psychologist', 'wound', 'exhaustion', 'synergy', 'contracts', 'hierarchy',
    'pregnancy', 'self_development', 'school', 'strip_club', 'pleasure_house',
    'beauty_salon', 'rest_zone', 'race', 'market_improvements', 'bankruptcy',
    'buildings', 'building_materials', 'employees', 'decrees', 'city_economy',
    'events', 'event', 'employees_engine', 'venue_engines', 'game'
]

getter_code = '''

# Dynamic snake_case aliases for test compatibility
def __getattr__(name: str):
    """Provide snake_case aliases for camelCase functions/classes."""
    def _snake_to_camel(s: str) -> str:
        parts = s.split('_')
        return parts[0] + ''.join(p.capitalize() for p in parts[1:])
    camel_name = _snake_to_camel(name)
    if camel_name in globals():
        return globals()[camel_name]
    if name in globals():
        return globals()[name]
    raise AttributeError(f"module 'emporium_core.engines.{module}' has no attribute '{name}'")
'''

for module in modules:
    path = f'E:\\emporium\\emporium_python\\emporium_core\\engines\\{module}.py'
    try:
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
        if '__getattr__' not in content:
            with open(path, 'a', encoding='utf-8') as f:
                f.write(getter_code.replace('{module}', module))
            print(f'Added __getattr__ to {module}')
        else:
            print(f'{module} already has __getattr__')
    except FileNotFoundError:
        print(f'{module} not found')

print("Done!")