with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix BuyerStanding - add defaults for scandals and lockedUntilWeek
old = """@dataclass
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
    }"""

new = """@dataclass
class BuyerStanding:
    buyerType: str  # noqa: N815
    reputation: float
    scandals: float = 0.0  # noqa: N815
    lockedUntilWeek: float = 0.0  # noqa: N815
    lastActiveWeek: float | None = None  # noqa: N815
    buyer_type: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    locked_until_week: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    last_active_week: float | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'buyer_type': 'buyerType',
        'locked_until_week': 'lockedUntilWeek',
        'last_active_week': 'lastActiveWeek',
    }"""

if old in content:
    content = content.replace(old, new)
    print('Replaced BuyerStanding')
else:
    print('BuyerStanding not found')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')