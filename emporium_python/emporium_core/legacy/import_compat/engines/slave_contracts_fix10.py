with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix UnrestAssessment - reorder fields properly
old1 = """@dataclass
class UnrestAssessment:
    unrestIndex: int  # noqa: N815
    unrest_index: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    escapeChance: int  # noqa: N815
    escape_chance: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    atRiskIds: list[str]  # noqa: N815
    at_risk_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'unrest_index': 'unrestIndex',
        'escape_chance': 'escapeChance',
        'at_risk_ids': 'atRiskIds',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["unrestIndex", "escapeChance", "atRiskIds", "unrest_index", "escape_chance", "at_risk_ids"]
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
    def unrest_index(self) -> int:
        return self.unrestIndex

    @property
    def escape_chance(self) -> int:
        return self.escapeChance

    @property
    def at_risk_ids(self) -> list[str]:
        return self.atRiskIds"""

new1 = """@dataclass
class UnrestAssessment:
    unrestIndex: int  # noqa: N815
    escapeChance: int  # noqa: N815
    atRiskIds: list[str]  # noqa: N815
    unrest_index: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    escape_chance: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    at_risk_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'unrest_index': 'unrestIndex',
        'escape_chance': 'escapeChance',
        'at_risk_ids': 'atRiskIds',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["unrestIndex", "escapeChance", "atRiskIds", "unrest_index", "escape_chance", "at_risk_ids"]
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
    def unrest_index(self) -> int:
        return self.unrestIndex

    @property
    def escape_chance(self) -> int:
        return self.escapeChance

    @property
    def at_risk_ids(self) -> list[str]:
        return self.atRiskIds"""

if old1 in content:
    content = content.replace(old1, new1)
    print('Replaced UnrestAssessment')
else:
    print('UnrestAssessment not found')

# Fix SponsorshipContract - reorder fields properly
old2 = """@dataclass
class SponsorshipContract:
    id: str
    sponsorName: str  # noqa: N815
    sponsor_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    logoPlacement: SponsorshipLogoPlacement  # noqa: N815
    logo_placement: SponsorshipLogoPlacement = field(default="arena_banner", init=True, repr=False, compare=False)  # noqa: N815
    weeklyPayout: float  # noqa: N815
    weekly_payout: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    durationWeeks: int  # noqa: N815
    duration_weeks: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    weeksRemaining: int  # noqa: N815
    weeks_remaining: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    arenaImpressions: int  # noqa: N815
    arena_impressions: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    status: Literal["offered", "active", "completed", "cancelled"]
    signedWeek: int  # noqa: N815
    signed_week: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    minArenaRank: int | None = None  # noqa: N815
    min_arena_rank: int | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    weeklyReputationBonus: float | None = None  # noqa: N815
    weekly_reputation_bonus: float | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'sponsor_name': 'sponsorName',
        'logo_placement': 'logoPlacement',
        'weekly_payout': 'weeklyPayout',
        'duration_weeks': 'durationWeeks',
        'weeks_remaining': 'weeksRemaining',
        'arena_impressions': 'arenaImpressions',
        'signed_week': 'signedWeek',
        'min_arena_rank': 'minArenaRank',
        'weekly_reputation_bonus': 'weeklyReputationBonus',
    }

    def __init__(self, *args, **kwargs):
        field_names = [
            "id", "sponsorName", "logoPlacement", "weeklyPayout", "durationWeeks",
            "weeksRemaining", "arenaImpressions", "status", "signedWeek", "minArenaRank", "weeklyReputationBonus",
            "sponsor_name", "logo_placement", "weekly_payout", "duration_weeks", "weeks_remaining",
            "arena_impressions", "signed_week", "min_arena_rank", "weekly_reputation_bonus",
        ]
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
    def sponsor_name(self) -> str:
        return self.sponsorName

    @property
    def logo_placement(self) -> SponsorshipLogoPlacement:
        return self.logoPlacement

    @property
    def weekly_payout(self) -> float:
        return self.weeklyPayout

    @property
    def duration_weeks(self) -> int:
        return self.durationWeeks

    @property
    def weeks_remaining(self) -> int:
        return self.weeksRemaining

    @property
    def arena_impressions(self) -> int:
        return self.arenaImpressions

    @property
    def signed_week(self) -> int:
        return self.signedWeek

    @property
    def min_arena_rank(self) -> int | None:
        return self.minArenaRank

    @property
    def weekly_reputation_bonus(self) -> float | None:
        return self.weeklyReputationBonus"""

new2 = """@dataclass
class SponsorshipContract:
    id: str
    sponsorName: str  # noqa: N815
    logoPlacement: SponsorshipLogoPlacement  # noqa: N815
    weeklyPayout: float  # noqa: N815
    durationWeeks: int  # noqa: N815
    weeksRemaining: int  # noqa: N815
    arenaImpressions: int  # noqa: N815
    status: Literal["offered", "active", "completed", "cancelled"]
    signedWeek: int  # noqa: N815
    minArenaRank: int | None = None  # noqa: N815
    weeklyReputationBonus: float | None = None  # noqa: N815
    sponsor_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    logo_placement: SponsorshipLogoPlacement = field(default="arena_banner", init=True, repr=False, compare=False)  # noqa: N815
    weekly_payout: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    duration_weeks: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    weeks_remaining: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    arena_impressions: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    signed_week: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    min_arena_rank: int | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    weekly_reputation_bonus: float | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'sponsor_name': 'sponsorName',
        'logo_placement': 'logoPlacement',
        'weekly_payout': 'weeklyPayout',
        'duration_weeks': 'durationWeeks',
        'weeks_remaining': 'weeksRemaining',
        'arena_impressions': 'arenaImpressions',
        'signed_week': 'signedWeek',
        'min_arena_rank': 'minArenaRank',
        'weekly_reputation_bonus': 'weeklyReputationBonus',
    }

    def __init__(self, *args, **kwargs):
        field_names = [
            "id", "sponsorName", "logoPlacement", "weeklyPayout", "durationWeeks",
            "weeksRemaining", "arenaImpressions", "status", "signedWeek", "minArenaRank", "weeklyReputationBonus",
            "sponsor_name", "logo_placement", "weekly_payout", "duration_weeks", "weeks_remaining",
            "arena_impressions", "signed_week", "min_arena_rank", "weekly_reputation_bonus",
        ]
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
    def sponsor_name(self) -> str:
        return self.sponsorName

    @property
    def logo_placement(self) -> SponsorshipLogoPlacement:
        return self.logoPlacement

    @property
    def weekly_payout(self) -> float:
        return self.weeklyPayout

    @property
    def duration_weeks(self) -> int:
        return self.durationWeeks

    @property
    def weeks_remaining(self) -> int:
        return self.weeksRemaining

    @property
    def arena_impressions(self) -> int:
        return self.arenaImpressions

    @property
    def signed_week(self) -> int:
        return self.signedWeek

    @property
    def min_arena_rank(self) -> int | None:
        return self.minArenaRank

    @property
    def weekly_reputation_bonus(self) -> float | None:
        return self.weeklyReputationBonus"""

if old2 in content:
    content = content.replace(old2, new2)
    print('Replaced SponsorshipContract')
else:
    print('SponsorshipContract not found')

# Fix SponsorshipAdvance - reorder fields properly
old3 = """@dataclass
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

new3 = """@dataclass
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

if old3 in content:
    content = content.replace(old3, new3)
    print('Replaced SponsorshipAdvance')
else:
    print('SponsorshipAdvance not found')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')