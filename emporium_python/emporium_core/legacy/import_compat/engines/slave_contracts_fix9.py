with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix BuyerStanding - reorder fields properly
old = """@dataclass
class BuyerStanding:
    buyerType: str  # noqa: N815
    buyer_type: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    reputation: float
    scandals: float
    lockedUntilWeek: float  # noqa: N815
    locked_until_week: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    lastActiveWeek: float | None = None  # noqa: N815
    last_active_week: float | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'buyer_type': 'buyerType',
        'locked_until_week': 'lockedUntilWeek',
        'last_active_week': 'lastActiveWeek',
    }

    def __init__(self, *args, **kwargs):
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
            object.__setattr__(self, field_name, field_value)

    @property
    def buyer_type(self) -> str:
        return self.buyerType

    @property
    def locked_until_week(self) -> float:
        return self.lockedUntilWeek

    @property
    def last_active_week(self) -> float | None:
        return self.lastActiveWeek"""

new = """@dataclass
class BuyerStanding:
    buyerType: str  # noqa: N815
    reputation: float
    scandals: float
    lockedUntilWeek: float  # noqa: N815
    lastActiveWeek: float | None = None  # noqa: N815
    buyer_type: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    locked_until_week: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    last_active_week: float | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'buyer_type': 'buyerType',
        'locked_until_week': 'lockedUntilWeek',
        'last_active_week': 'lastActiveWeek',
    }

    def __init__(self, *args, **kwargs):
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
            object.__setattr__(self, field_name, field_value)

    @property
    def buyer_type(self) -> str:
        return self.buyerType

    @property
    def locked_until_week(self) -> float:
        return self.lockedUntilWeek

    @property
    def last_active_week(self) -> float | None:
        return self.lastActiveWeek"""

if old in content:
    content = content.replace(old, new)
    print('Replaced BuyerStanding')
else:
    print('BuyerStanding not found')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')