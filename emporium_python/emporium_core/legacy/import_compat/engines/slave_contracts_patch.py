import re

with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

old = """@dataclass(slots=True)
class ContractKpiReward:
    money: float
    reputation: float
    deadlineMet: bool  # noqa: N815
    overDelivered: int  # noqa: N815



@dataclass(slots=True)
class ClaimKpiResult:
    contract: SlaveBuyerContract
    reward: ContractKpiReward | None


@dataclass(slots=True)
class DeliverResult:
    contract: SlaveBuyerContract
    deliveredIds: list[str]  # noqa: N815
    overdelivery: int"""

new = """@dataclass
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
        return self.overDelivered


@dataclass
class ClaimKpiResult:
    contract: SlaveBuyerContract
    reward: ContractKpiReward | None

    def __iter__(self):
        return iter((self.contract, self.reward))


@dataclass
class DeliverResult:
    contract: SlaveBuyerContract
    deliveredIds: list[str]  # noqa: N815
    delivered_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815
    overdelivery: int

    def __iter__(self):
        return iter((self.contract, self.deliveredIds, self.overdelivery))

    @property
    def delivered_ids(self) -> list[str]:
        return self.deliveredIds"""

if old in content:
    content = content.replace(old, new)
    with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
        f.write(content)
    print('Replaced successfully')
else:
    print('Not found')
    # Debug
    idx = content.find('@dataclass(slots=True)\nclass ContractKpiReward:')
    print(f'Found at: {idx}')
    if idx >= 0:
        print(repr(content[idx:idx+200]))