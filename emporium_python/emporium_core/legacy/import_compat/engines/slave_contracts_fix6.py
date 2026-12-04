with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix CaravanRegionFlow - reorder fields properly
old1 = """@dataclass
class CaravanRegionFlow:
    regionId: str  # noqa: N815
    region_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    regionName: str  # noqa: N815
    region_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    caravansDelivered: int  # noqa: N815
    caravans_delivered: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'region_id': 'regionId',
        'region_name': 'regionName',
        'caravans_delivered': 'caravansDelivered',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["regionId", "regionName", "caravansDelivered", "region_id", "region_name", "caravans_delivered"]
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
    def region_id(self) -> str:
        return self.regionId

    @property
    def region_name(self) -> str:
        return self.regionName

    @property
    def caravans_delivered(self) -> int:
        return self.caravansDelivered"""

new1 = """@dataclass
class CaravanRegionFlow:
    regionId: str  # noqa: N815
    regionName: str  # noqa: N815
    caravansDelivered: int  # noqa: N815
    region_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    region_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    caravans_delivered: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'region_id': 'regionId',
        'region_name': 'regionName',
        'caravans_delivered': 'caravansDelivered',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["regionId", "regionName", "caravansDelivered", "region_id", "region_name", "caravans_delivered"]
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
    def region_id(self) -> str:
        return self.regionId

    @property
    def region_name(self) -> str:
        return self.regionName

    @property
    def caravans_delivered(self) -> int:
        return self.caravansDelivered"""

if old1 in content:
    content = content.replace(old1, new1)
    print('Replaced CaravanRegionFlow')
else:
    print('CaravanRegionFlow not found')

# Fix TradeSupplyContract - reorder fields properly
old2 = """@dataclass
class TradeSupplyContract:
    id: str
    channel: str
    regionId: str  # noqa: N815
    region_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    regionName: str  # noqa: N815
    region_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    buyerName: str  # noqa: N815
    buyer_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    title: str
    description: str
    caravansDelivered: int  # noqa: N815
    caravans_delivered: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    pricePerHead: float  # noqa: N815
    price_per_head: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    weeklyQuantity: int  # noqa: N815
    weekly_quantity: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    quality: SlaveQuality
    signed: bool
    startWeek: int  # noqa: N815
    start_week: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    termWeeks: int  # noqa: N815
    term_weeks: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    weeksRemaining: int  # noqa: N815
    weeks_remaining: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    purchasedThisWeek: int  # noqa: N815
    purchased_this_week: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    totalPurchased: int  # noqa: N815
    total_purchased: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    totalSpent: float  # noqa: N815
    total_spent: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    status: Literal["active", "completed"]
    supplyRiskPercent: float | None = None  # noqa: N815
    supply_risk_percent: float | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    lastRiskReason: str | None = None  # noqa: N815
    last_risk_reason: str | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'region_id': 'regionId',
        'region_name': 'regionName',
        'buyer_name': 'buyerName',
        'caravans_delivered': 'caravansDelivered',
        'price_per_head': 'pricePerHead',
        'weekly_quantity': 'weeklyQuantity',
        'start_week': 'startWeek',
        'term_weeks': 'termWeeks',
        'weeks_remaining': 'weeksRemaining',
        'purchased_this_week': 'purchasedThisWeek',
        'total_purchased': 'totalPurchased',
        'total_spent': 'totalSpent',
        'supply_risk_percent': 'supplyRiskPercent',
        'last_risk_reason': 'lastRiskReason',
    }

    def __init__(self, *args, **kwargs):
        field_names = [
            "id", "channel", "regionId", "regionName", "buyerName", "title", "description",
            "caravansDelivered", "pricePerHead", "weeklyQuantity", "quality", "signed",
            "startWeek", "termWeeks", "weeksRemaining", "purchasedThisWeek", "totalPurchased",
            "totalSpent", "status", "supplyRiskPercent", "lastRiskReason",
            "region_id", "region_name", "buyer_name", "caravans_delivered", "price_per_head",
            "weekly_quantity", "start_week", "term_weeks", "weeks_remaining",
            "purchased_this_week", "total_purchased", "total_spent", "supply_risk_percent",
            "last_risk_reason",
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
    def region_id(self) -> str:
        return self.regionId

    @property
    def region_name(self) -> str:
        return self.regionName

    @property
    def buyer_name(self) -> str:
        return self.buyerName

    @property
    def caravans_delivered(self) -> int:
        return self.caravansDelivered

    @property
    def price_per_head(self) -> float:
        return self.pricePerHead

    @property
    def weekly_quantity(self) -> int:
        return self.weeklyQuantity

    @property
    def start_week(self) -> int:
        return self.startWeek

    @property
    def term_weeks(self) -> int:
        return self.termWeeks

    @property
    def weeks_remaining(self) -> int:
        return self.weeksRemaining

    @property
    def purchased_this_week(self) -> int:
        return self.purchasedThisWeek

    @property
    def total_purchased(self) -> int:
        return self.totalPurchased

    @property
    def total_spent(self) -> float:
        return self.totalSpent

    @property
    def supply_risk_percent(self) -> float | None:
        return self.supplyRiskPercent

    @property
    def last_risk_reason(self) -> str | None:
        return self.lastRiskReason"""

new2 = """@dataclass
class TradeSupplyContract:
    id: str
    channel: str
    regionId: str  # noqa: N815
    regionName: str  # noqa: N815
    buyerName: str  # noqa: N815
    title: str
    description: str
    caravansDelivered: int  # noqa: N815
    pricePerHead: float  # noqa: N815
    weeklyQuantity: int  # noqa: N815
    quality: SlaveQuality
    signed: bool
    startWeek: int  # noqa: N815
    termWeeks: int  # noqa: N815
    weeksRemaining: int  # noqa: N815
    purchasedThisWeek: int  # noqa: N815
    totalPurchased: int  # noqa: N815
    totalSpent: float  # noqa: N815
    status: Literal["active", "completed"]
    supplyRiskPercent: float | None = None  # noqa: N815
    lastRiskReason: str | None = None  # noqa: N815
    region_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    region_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    buyer_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    caravans_delivered: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    price_per_head: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    weekly_quantity: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    start_week: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    term_weeks: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    weeks_remaining: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    purchased_this_week: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    total_purchased: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    total_spent: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    supply_risk_percent: float | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    last_risk_reason: str | None = field(default=None, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'region_id': 'regionId',
        'region_name': 'regionName',
        'buyer_name': 'buyerName',
        'caravans_delivered': 'caravansDelivered',
        'price_per_head': 'pricePerHead',
        'weekly_quantity': 'weeklyQuantity',
        'start_week': 'startWeek',
        'term_weeks': 'termWeeks',
        'weeks_remaining': 'weeksRemaining',
        'purchased_this_week': 'purchasedThisWeek',
        'total_purchased': 'totalPurchased',
        'total_spent': 'totalSpent',
        'supply_risk_percent': 'supplyRiskPercent',
        'last_risk_reason': 'lastRiskReason',
    }

    def __init__(self, *args, **kwargs):
        field_names = [
            "id", "channel", "regionId", "regionName", "buyerName", "title", "description",
            "caravansDelivered", "pricePerHead", "weeklyQuantity", "quality", "signed",
            "startWeek", "termWeeks", "weeksRemaining", "purchasedThisWeek", "totalPurchased",
            "totalSpent", "status", "supplyRiskPercent", "lastRiskReason",
            "region_id", "region_name", "buyer_name", "caravans_delivered", "price_per_head",
            "weekly_quantity", "start_week", "term_weeks", "weeks_remaining",
            "purchased_this_week", "total_purchased", "total_spent", "supply_risk_percent",
            "last_risk_reason",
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
    def region_id(self) -> str:
        return self.regionId

    @property
    def region_name(self) -> str:
        return self.regionName

    @property
    def buyer_name(self) -> str:
        return self.buyerName

    @property
    def caravans_delivered(self) -> int:
        return self.caravansDelivered

    @property
    def price_per_head(self) -> float:
        return self.pricePerHead

    @property
    def weekly_quantity(self) -> int:
        return self.weeklyQuantity

    @property
    def start_week(self) -> int:
        return self.startWeek

    @property
    def term_weeks(self) -> int:
        return self.termWeeks

    @property
    def weeks_remaining(self) -> int:
        return self.weeksRemaining

    @property
    def purchased_this_week(self) -> int:
        return self.purchasedThisWeek

    @property
    def total_purchased(self) -> int:
        return self.totalPurchased

    @property
    def total_spent(self) -> float:
        return self.totalSpent

    @property
    def supply_risk_percent(self) -> float | None:
        return self.supplyRiskPercent

    @property
    def last_risk_reason(self) -> str | None:
        return self.lastRiskReason"""

if old2 in content:
    content = content.replace(old2, new2)
    print('Replaced TradeSupplyContract')
else:
    print('TradeSupplyContract not found')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')