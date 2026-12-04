with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix BuySupplyResult - reorder fields properly
old = """@dataclass
class BuySupplyResult:
    contract: TradeSupplyContract
    bought: list[Character]
    cost: float
    disrupted: bool
    riskPercent: float  # noqa: N815
    risk_percent: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    reason: str
    _SNAKE_TO_CAMEL = {
        'risk_percent': 'riskPercent',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["contract", "bought", "cost", "disrupted", "riskPercent", "reason", "risk_percent"]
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
    
    def __iter__(self):
        return iter((self.contract, self.bought, self.cost, self.disrupted, self.riskPercent, self.reason))

    @property
    def risk_percent(self) -> float:
        return self.riskPercent"""

new = """@dataclass
class BuySupplyResult:
    contract: TradeSupplyContract
    bought: list[Character]
    cost: float
    disrupted: bool
    riskPercent: float  # noqa: N815
    reason: str
    risk_percent: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'risk_percent': 'riskPercent',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["contract", "bought", "cost", "disrupted", "riskPercent", "reason", "risk_percent"]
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
    
    def __iter__(self):
        return iter((self.contract, self.bought, self.cost, self.disrupted, self.riskPercent, self.reason))

    @property
    def risk_percent(self) -> float:
        return self.riskPercent"""

if old in content:
    content = content.replace(old, new)
    print('Replaced BuySupplyResult')
else:
    print('BuySupplyResult not found')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')