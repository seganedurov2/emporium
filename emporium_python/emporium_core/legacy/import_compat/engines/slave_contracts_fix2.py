with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix DeliverResult - reorder fields so non-default come first
old = """@dataclass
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

new = """@dataclass
class DeliverResult:
    contract: SlaveBuyerContract
    deliveredIds: list[str]  # noqa: N815
    overdelivery: int
    delivered_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815

    def __iter__(self):
        return iter((self.contract, self.deliveredIds, self.overdelivery))

    @property
    def delivered_ids(self) -> list[str]:
        return self.deliveredIds"""

if old in content:
    content = content.replace(old, new)
    print('Fixed DeliverResult field order')
else:
    print('DeliverResult not found for fix')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')