with open('emporium_core/engines/capture_ops.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix CaptureOperation - reorder fields properly
old = """@dataclass
class CaptureOperation:
    id: str
    codename: str
    targetName: str  # noqa: N815
    target_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    targetRegionId: str  # noqa: N815
    target_region_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    targetRegionName: str  # noqa: N815
    target_region_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    targetQuality: CaptureTargetQuality  # noqa: N815
    target_quality: CaptureTargetQuality = field(default="medium", init=True, repr=False, compare=False)  # noqa: N815
    upfrontCost: float  # noqa: N815
    upfront_cost: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    bounty: float
    leaderId: str  # noqa: N815
    leader_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    leaderName: str  # noqa: N815
    leader_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    squadIds: list[str]  # noqa: N815
    squad_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815
    squadSize: int  # noqa: N815
    squad_size: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    squadAvgSkill: float  # noqa: N815
    squad_avg_skill: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    squadAvgLoyalty: float  # noqa: N815
    squad_avg_loyalty: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    weeksTotal: int  # noqa: N815
    weeks_total: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    weeksRemaining: int  # noqa: N815
    weeks_remaining: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    status: CaptureOperationStatus
    raidsTriggered: int  # noqa: N815
    raids_triggered: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    captureChance: float  # noqa: N815
    capture_chance: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    routeDanger: float  # noqa: N815
    route_danger: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'target_name': 'targetName',
        'target_region_id': 'targetRegionId',
        'target_region_name': 'targetRegionName',
        'target_quality': 'targetQuality',
        'upfront_cost': 'upfrontCost',
        'leader_id': 'leaderId',
        'leader_name': 'leaderName',
        'squad_ids': 'squadIds',
        'squad_size': 'squadSize',
        'squad_avg_skill': 'squadAvgSkill',
        'squad_avg_loyalty': 'squadAvgLoyalty',
        'weeks_total': 'weeksTotal',
        'weeks_remaining': 'weeksRemaining',
        'raids_triggered': 'raidsTriggered',
        'capture_chance': 'captureChance',
        'route_danger': 'routeDanger',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["id", "codename", "targetName", "targetRegionId", "targetRegionName", "targetQuality", "upfrontCost", "bounty", "leaderId", "leaderName", "squadIds", "squadSize", "squadAvgSkill", "squadAvgLoyalty", "weeksTotal", "weeksRemaining", "status", "raidsTriggered", "captureChance", "routeDanger", "target_name", "target_region_id", "target_region_name", "target_quality", "upfront_cost", "leader_id", "leader_name", "squad_ids", "squad_size", "squad_avg_skill", "squad_avg_loyalty", "weeks_total", "weeks_remaining", "raids_triggered", "capture_chance", "route_danger"]
        if args:
            for i, arg in enumerate(args):
                if i < len(field_names):
                    kwargs[field_names[i]] = arg
        converted = {}
        snake_case_keys = {k for k in kwargs if k in self._SNAKE_TO_CAMEL and k != self._SNAKE_TO_CAMEL[k]}
        # First pass: handle camelCase keys
        for k, v in kwargs.items():
            if k in snake_case_keys:
                continue
            camel_key = self._SNAKE_TO_CAMEL.get(k, k)
            converted[camel_key] = v
        # Second pass: handle snake_case keys only if camelCase equivalent not already set
        for k in snake_case_keys:
            camel_key = self._SNAKE_TO_CAMEL[k]
            if camel_key not in converted:
                converted[camel_key] = kwargs[k]
        object.__setattr__(self, '__dict__', {})"""

new = """@dataclass
class CaptureOperation:
    id: str
    codename: str
    targetName: str  # noqa: N815
    targetRegionId: str  # noqa: N815
    targetRegionName: str  # noqa: N815
    targetQuality: CaptureTargetQuality  # noqa: N815
    upfrontCost: float  # noqa: N815
    bounty: float
    leaderId: str  # noqa: N815
    leaderName: str  # noqa: N815
    squadIds: list[str]  # noqa: N815
    squadSize: int  # noqa: N815
    squadAvgSkill: float  # noqa: N815
    squadAvgLoyalty: float  # noqa: N815
    weeksTotal: int  # noqa: N815
    weeksRemaining: int  # noqa: N815
    status: CaptureOperationStatus
    raidsTriggered: int  # noqa: N815
    captureChance: float  # noqa: N815
    routeDanger: float  # noqa: N815
    target_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    target_region_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    target_region_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    target_quality: CaptureTargetQuality = field(default="medium", init=True, repr=False, compare=False)  # noqa: N815
    upfront_cost: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    leader_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    leader_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    squad_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815
    squad_size: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    squad_avg_skill: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    squad_avg_loyalty: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    weeks_total: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    weeks_remaining: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    raids_triggered: int = field(default=0, init=True, repr=False, compare=False)  # noqa: N815
    capture_chance: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    route_danger: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'target_name': 'targetName',
        'target_region_id': 'targetRegionId',
        'target_region_name': 'targetRegionName',
        'target_quality': 'targetQuality',
        'upfront_cost': 'upfrontCost',
        'leader_id': 'leaderId',
        'leader_name': 'leaderName',
        'squad_ids': 'squadIds',
        'squad_size': 'squadSize',
        'squad_avg_skill': 'squadAvgSkill',
        'squad_avg_loyalty': 'squadAvgLoyalty',
        'weeks_total': 'weeksTotal',
        'weeks_remaining': 'weeksRemaining',
        'raids_triggered': 'raidsTriggered',
        'capture_chance': 'captureChance',
        'route_danger': 'routeDanger',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["id", "codename", "targetName", "targetRegionId", "targetRegionName", "targetQuality", "upfrontCost", "bounty", "leaderId", "leaderName", "squadIds", "squadSize", "squadAvgSkill", "squadAvgLoyalty", "weeksTotal", "weeksRemaining", "status", "raidsTriggered", "captureChance", "routeDanger", "target_name", "target_region_id", "target_region_name", "target_quality", "upfront_cost", "leader_id", "leader_name", "squad_ids", "squad_size", "squad_avg_skill", "squad_avg_loyalty", "weeks_total", "weeks_remaining", "raids_triggered", "capture_chance", "route_danger"]
        if args:
            for i, arg in enumerate(args):
                if i < len(field_names):
                    kwargs[field_names[i]] = arg
        converted = {}
        snake_case_keys = {k for k in kwargs if k in self._SNAKE_TO_CAMEL and k != self._SNAKE_TO_CAMEL[k]}
        # First pass: handle camelCase keys
        for k, v in kwargs.items():
            if k in snake_case_keys:
                continue
            camel_key = self._SNAKE_TO_CAMEL.get(k, k)
            converted[camel_key] = v
        # Second pass: handle snake_case keys only if camelCase equivalent not already set
        for k in snake_case_keys:
            camel_key = self._SNAKE_TO_CAMEL[k]
            if camel_key not in converted:
                converted[camel_key] = kwargs[k]
        object.__setattr__(self, '__dict__', {})"""

if old in content:
    content = content.replace(old, new)
    print('Replaced CaptureOperation')
else:
    print('CaptureOperation not found')

with open('emporium_core/engines/capture_ops.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')