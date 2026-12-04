with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix SponsorshipAdvance - add __iter__ method
old1 = """@dataclass
class SponsorshipAdvance:
    contracts: list[SponsorshipContract]
    expired: list[SponsorshipContract]
    revenue: float
    reputationBonus: float  # noqa: N815
    reputation_bonus: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'reputation_bonus': 'reputationBonus',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["contracts", "expired", "revenue", "reputationBonus", "reputation_bonus"]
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
    def reputation_bonus(self) -> float:
        return self.reputationBonus"""

new1 = """@dataclass
class SponsorshipAdvance:
    contracts: list[SponsorshipContract]
    expired: list[SponsorshipContract]
    revenue: float
    reputationBonus: float  # noqa: N815
    reputation_bonus: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'reputation_bonus': 'reputationBonus',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["contracts", "expired", "revenue", "reputationBonus", "reputation_bonus"]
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
        return iter((self.contracts, self.expired, self.revenue, self.reputationBonus))

    @property
    def reputation_bonus(self) -> float:
        return self.reputationBonus"""

if old1 in content:
    content = content.replace(old1, new1)
    print('Replaced SponsorshipAdvance')
else:
    print('SponsorshipAdvance not found')

# Fix applySlaveBreaking - add optional random parameter
old2 = """def applySlaveBreaking(char: Character) -> Character:  # noqa: N802
    new_submission = min(100, char.submission + math.floor(random.random() * 4) + 3)
    new_loyalty = min(100, char.loyalty + math.floor(random.random() * 3) + 1)
    return replace(char, submission=new_submission, loyalty=new_loyalty)"""

new2 = """def applySlaveBreaking(char: Character, random: RandomFn = random.random) -> Character:  # noqa: N802, A002
    new_submission = min(100, char.submission + math.floor(random() * 4) + 3)
    new_loyalty = min(100, char.loyalty + math.floor(random() * 3) + 1)
    return replace(char, submission=new_submission, loyalty=new_loyalty)"""

if old2 in content:
    content = content.replace(old2, new2)
    print('Replaced applySlaveBreaking')
else:
    print('applySlaveBreaking not found')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')