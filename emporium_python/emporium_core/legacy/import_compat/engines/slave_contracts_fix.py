with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix ContractKpiReward - reorder fields so non-default come first
old = """@dataclass
class ContractKpiReward:
    money: float
    reputation: float
    deadlineMet: bool  # noqa: N815
    deadline_met: bool = field(default=False, init=True, repr=False, compare=False)  # noqa: N815
    overDelivered: int  # noqa: N815
    over_delivered: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'deadline_met': 'deadlineMet',
        'over_delivered': 'overDelivered',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["money", "reputation", "deadlineMet", "overDelivered", "deadline_met", "over_delivered"]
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
        return iter((self.money, self.reputation, self.deadlineMet, self.overDelivered))

    @property
    def deadline_met(self) -> bool:
        return self.deadlineMet

    @property
    def over_delivered(self) -> int:
        return self.overDelivered"""

new = """@dataclass
class ContractKpiReward:
    money: float
    reputation: float
    deadlineMet: bool  # noqa: N815
    overDelivered: int  # noqa: N815
    deadline_met: bool = field(default=False, init=True, repr=False, compare=False)  # noqa: N815
    over_delivered: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'deadline_met': 'deadlineMet',
        'over_delivered': 'overDelivered',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["money", "reputation", "deadlineMet", "overDelivered", "deadline_met", "over_delivered"]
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
        return iter((self.money, self.reputation, self.deadlineMet, self.overDelivered))

    @property
    def deadline_met(self) -> bool:
        return self.deadlineMet

    @property
    def over_delivered(self) -> int:
        return self.overDelivered"""

if old in content:
    content = content.replace(old, new)
    print('Fixed ContractKpiReward field order')
else:
    print('ContractKpiReward not found for fix')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')