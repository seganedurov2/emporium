with open('emporium_core/engines/capture_ops.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix CaptureDispatchParams - reorder fields properly
old1 = """@dataclass
class CaptureDispatchParams:
    codename: str
    targetRegionId: str  # noqa: N815
    target_region_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    targetRegionName: str  # noqa: N815
    target_region_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    targetQuality: CaptureTargetQuality  # noqa: N815
    target_quality: CaptureTargetQuality = field(default="medium", init=True, repr=False, compare=False)  # noqa: N815
    budget: float
    squad: list[Character]
    _SNAKE_TO_CAMEL = {
        'target_region_id': 'targetRegionId',
        'target_region_name': 'targetRegionName',
        'target_quality': 'targetQuality',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["codename", "targetRegionId", "targetRegionName", "targetQuality", "budget", "squad", "target_region_id", "target_region_name", "target_quality"]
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
    def target_region_id(self) -> str:
        return self.targetRegionId

    @property
    def target_region_name(self) -> str:
        return self.targetRegionName

    @property
    def target_quality(self) -> CaptureTargetQuality:
        return self.targetQuality"""

new1 = """@dataclass
class CaptureDispatchParams:
    codename: str
    targetRegionId: str  # noqa: N815
    targetRegionName: str  # noqa: N815
    targetQuality: CaptureTargetQuality  # noqa: N815
    budget: float
    squad: list[Character]
    target_region_id: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    target_region_name: str = field(default="", init=True, repr=False, compare=False)  # noqa: N815
    target_quality: CaptureTargetQuality = field(default="medium", init=True, repr=False, compare=False)  # noqa: N815
    _SNAKE_TO_CAMEL = {
        'target_region_id': 'targetRegionId',
        'target_region_name': 'targetRegionName',
        'target_quality': 'targetQuality',
    }

    def __init__(self, *args, **kwargs):
        field_names = ["codename", "targetRegionId", "targetRegionName", "targetQuality", "budget", "squad", "target_region_id", "target_region_name", "target_quality"]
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
    def target_region_id(self) -> str:
        return self.targetRegionId

    @property
    def target_region_name(self) -> str:
        return self.targetRegionName

    @property
    def target_quality(self) -> CaptureTargetQuality:
        return self.targetQuality"""

if old1 in content:
    content = content.replace(old1, new1)
    print('Replaced CaptureDispatchParams')
else:
    print('CaptureDispatchParams not found')

with open('emporium_core/engines/capture_ops.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')