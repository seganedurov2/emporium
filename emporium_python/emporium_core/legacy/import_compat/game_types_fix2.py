with open('emporium_core/game_types.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix Dependent class - reorder fields properly
old = """@dataclass
class Dependent:
    id: str
    name: str
    gender: Literal["female", "male"]
    regionId: str
    region_id: str = field(default="", init=True, repr=False, compare=False)
    ageDays: int
    age_days: int = field(default=0, init=True, repr=False, compare=False)
    guardianName: str
    guardian_name: str = field(default="", init=True, repr=False, compare=False)
    guardianCharacterId: str
    guardian_character_id: str = field(default="", init=True, repr=False, compare=False)
    _SNAKE_TO_CAMEL = {
        'region_id': 'regionId',
        'age_days': 'ageDays',
        'guardian_name': 'guardianName',
        'guardian_character_id': 'guardianCharacterId',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["id", "name", "gender", "regionId", "ageDays", "guardianName", "guardianCharacterId", "region_id", "age_days", "guardian_name", "guardian_character_id"]
        if args:
            for i, arg in enumerate(args):
                if i < len(field_names):
                    kwargs[field_names[i]] = arg
        converted = {}
        snake_case_keys = {k for k in kwargs if k in self._SNAKE_TO_CAMEL and k != self._SNAKE_TO_CAMEL[k]}
        camel_case_of_snake = {self._SNAKE_TO_CAMEL[k] for k in snake_case_keys}
        # First pass: handle camelCase keys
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
            object.__setattr__(self, field_name, field_value)

    @property
    def region_id(self) -> str:
        return self.regionId

    @property
    def age_days(self) -> int:
        return self.ageDays

    @property
    def guardian_name(self) -> str:
        return self.guardianName

    @property
    def guardian_character_id(self) -> str:
        return self.guardianCharacterId"""

new = """@dataclass
class Dependent:
    id: str
    name: str
    gender: Literal["female", "male"]
    regionId: str
    ageDays: int
    guardianName: str
    guardianCharacterId: str
    region_id: str = field(default="", init=True, repr=False, compare=False)
    age_days: int = field(default=0, init=True, repr=False, compare=False)
    guardian_name: str = field(default="", init=True, repr=False, compare=False)
    guardian_character_id: str = field(default="", init=True, repr=False, compare=False)
    _SNAKE_TO_CAMEL = {
        'region_id': 'regionId',
        'age_days': 'ageDays',
        'guardian_name': 'guardianName',
        'guardian_character_id': 'guardianCharacterId',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["id", "name", "gender", "regionId", "ageDays", "guardianName", "guardianCharacterId", "region_id", "age_days", "guardian_name", "guardian_character_id"]
        if args:
            for i, arg in enumerate(args):
                if i < len(field_names):
                    kwargs[field_names[i]] = arg
        converted = {}
        snake_case_keys = {k for k in kwargs if k in self._SNAKE_TO_CAMEL and k != self._SNAKE_TO_CAMEL[k]}
        camel_case_of_snake = {self._SNAKE_TO_CAMEL[k] for k in snake_case_keys}
        # First pass: handle camelCase keys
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
            object.__setattr__(self, field_name, field_value)

    @property
    def region_id(self) -> str:
        return self.regionId

    @property
    def age_days(self) -> int:
        return self.ageDays

    @property
    def guardian_name(self) -> str:
        return self.guardianName

    @property
    def guardian_character_id(self) -> str:
        return self.guardianCharacterId"""

if old in content:
    content = content.replace(old, new)
    print('Replaced Dependent')
else:
    print('Dependent not found')

with open('emporium_core/game_types.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')