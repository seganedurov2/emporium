with open('emporium_core/engines/slave_contracts.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix applyStandingOutcome - accept dict as third argument
old = """def applyStandingOutcome(  # noqa: N802
    map_: StandingMap | None,
    buyerType: str,  # noqa: N803
    completed: bool,
    scandal: bool,
    week: int,
    lockWeeks: int = 4,  # noqa: N803
) -> StandingMap:
    next_map: StandingMap = dict(map_ or {})
    current = getStanding(map_, buyerType)
    if scandal:
        next_map[buyerType] = replace(current, reputation=max(0, current.reputation - 3),
                                       scandals=current.scandals + 1, lockedUntilWeek=week + lockWeeks, lastActiveWeek=week)
    elif completed:
        next_map[buyerType] = replace(current, reputation=min(10, current.reputation + 1), lastActiveWeek=week)
    else:
        next_map[buyerType] = replace(current, lastActiveWeek=week)
    return next_map"""

new = """def applyStandingOutcome(  # noqa: N802
    map_: StandingMap | None,
    buyerType: str,  # noqa: N803
    completed: bool | dict = False,
    scandal: bool = False,
    week: int = 0,
    lockWeeks: int = 4,  # noqa: N803
) -> StandingMap:
    # Support dict argument for test compatibility
    if isinstance(completed, dict):
        params = completed
        completed = params.get('completed', False)
        scandal = params.get('scandal', False)
        week = params.get('week', 0)
    next_map: StandingMap = dict(map_ or {})
    current = getStanding(map_, buyerType)
    if scandal:
        next_map[buyerType] = replace(current, reputation=max(0, current.reputation - 3),
                                       scandals=current.scandals + 1, lockedUntilWeek=week + lockWeeks, lastActiveWeek=week)
    elif completed:
        next_map[buyerType] = replace(current, reputation=min(10, current.reputation + 1), lastActiveWeek=week)
    else:
        next_map[buyerType] = replace(current, lastActiveWeek=week)
    return next_map"""

if old in content:
    content = content.replace(old, new)
    print('Replaced applyStandingOutcome')
else:
    print('applyStandingOutcome not found')

with open('emporium_core/engines/slave_contracts.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')