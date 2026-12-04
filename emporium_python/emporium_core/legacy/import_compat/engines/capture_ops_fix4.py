with open('emporium_core/engines/capture_ops.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix CaptureResolution - reorder fields properly
old1 = """@dataclass
class CaptureResolution:
    operationId: str  # noqa: N815
    operation_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    codename: str
    success: bool
    captured: Character | None
    fundsDelta: float  # noqa: N815
    funds_delta: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    reputationDelta: float  # noqa: N815
    reputation_delta: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    squadLostIds: list[str]  # noqa: N815
    squad_lost_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815
    squadWoundedIds: list[str]  # noqa: N815
    squad_wounded_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815
    status: CaptureOperationStatus
    message: str
    _SNAKE_TO_CAMEL = {
        'operation_id': 'operationId',
        'funds_delta': 'fundsDelta',
        'reputation_delta': 'reputationDelta',
        'squad_lost_ids': 'squadLostIds',
        'squad_wounded_ids': 'squadWoundedIds',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["operationId", "codename", "success", "captured", "fundsDelta", "reputationDelta", "squadLostIds", "squadWoundedIds", "status", "message", "operation_id", "funds_delta", "reputation_delta", "squad_lost_ids", "squad_wounded_ids"]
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
        object.__setattr__(self, '__dict__', {})
        for field_name, field_value in converted.items():
            object.__setattr__(self, field_name, field_value)

    @property
    def operation_id(self) -> str:
        return self.operationId

    @property
    def funds_delta(self) -> float:
        return self.fundsDelta

    @property
    def reputation_delta(self) -> float:
        return self.reputationDelta

    @property
    def squad_lost_ids(self) -> list[str]:
        return self.squadLostIds

    @property
    def squad_wounded_ids(self) -> list[str]:
        return self.squadWoundedIds"""

new1 = """@dataclass
class CaptureResolution:
    operationId: str  # noqa: N815
    codename: str
    success: bool
    captured: Character | None
    fundsDelta: float  # noqa: N815
    reputationDelta: float  # noqa: N815
    squadLostIds: list[str]  # noqa: N815
    squadWoundedIds: list[str]  # noqa: N815
    status: CaptureOperationStatus
    message: str
    operation_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    funds_delta: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    reputation_delta: float = field(default=0.0, init=True, repr=False, compare=False)  # noqa: N815
    squad_lost_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815
    squad_wounded_ids: list[str] = field(default_factory=list, init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'operation_id': 'operationId',
        'funds_delta': 'fundsDelta',
        'reputation_delta': 'reputationDelta',
        'squad_lost_ids': 'squadLostIds',
        'squad_wounded_ids': 'squadWoundedIds',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["operationId", "codename", "success", "captured", "fundsDelta", "reputationDelta", "squadLostIds", "squadWoundedIds", "status", "message", "operation_id", "funds_delta", "reputation_delta", "squad_lost_ids", "squad_wounded_ids"]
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
        object.__setattr__(self, '__dict__', {})
        for field_name, field_value in converted.items():
            object.__setattr__(self, field_name, field_value)

    @property
    def operation_id(self) -> str:
        return self.operationId

    @property
    def funds_delta(self) -> float:
        return self.fundsDelta

    @property
    def reputation_delta(self) -> float:
        return self.reputationDelta

    @property
    def squad_lost_ids(self) -> list[str]:
        return self.squadLostIds

    @property
    def squad_wounded_ids(self) -> list[str]:
        return self.squadWoundedIds"""

if old1 in content:
    content = content.replace(old1, new1)
    print('Replaced CaptureResolution')
else:
    print('CaptureResolution not found')

with open('emporium_core/engines/capture_ops.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')