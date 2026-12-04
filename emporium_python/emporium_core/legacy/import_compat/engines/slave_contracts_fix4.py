with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Find and replace the entire DeliverResult class
old = """class DeliverResult:
    contract: SlaveBuyerContract
    deliveredIds: list[str]  # noqa: N815
    overdelivery: int
    delivered_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815

    def __iter__(self):
        return iter((self.contract, self.deliveredIds, self.overdelivery))

    @property
    def delivered_ids(self) -> list[str]:
        return self.deliveredIds

    @delivered_ids.setter
    def delivered_ids(self, value: list[str]) -> None:
        self.deliveredIds = value"""

new = """@dataclass
class DeliverResult:
    contract: SlaveBuyerContract
    deliveredIds: list[str]  # noqa: N815
    overdelivery: int
    delivered_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'delivered_ids': 'deliveredIds',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["contract", "deliveredIds", "overdelivery", "delivered_ids"]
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
        return iter((self.contract, self.deliveredIds, self.overdelivery))

    @property
    def delivered_ids(self) -> list[str]:
        return self.deliveredIds

    @delivered_ids.setter
    def delivered_ids(self, value: list[str]) -> None:
        self.deliveredIds = value"""

if old in content:
    content = content.replace(old, new)
    print('Replaced DeliverResult successfully')
else:
    print('DeliverResult not found')
    # Debug
    idx = content.find('class DeliverResult:')
    if idx >= 0:
        print('Found at:', idx)
        print(repr(content[idx:idx+500]))

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')