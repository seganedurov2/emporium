with open('emporium_core/engines/capture_ops.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Fix createCaptureOperation - accept dict or CaptureDispatchParams
old = """def createCaptureOperation(params: CaptureDispatchParams, random: RandomFn | None = None) -> CaptureOperation:  # noqa: N802
    rng = random or _random.random
    danger = routeDanger(params.targetRegionId)
    target = generateCaptureTarget(params.targetRegionId, params.targetQuality, rng)
    budget_factor = 0.8 + min(1, params.budget / max(1, BASE_BOUNTY[params.targetQuality])) * 0.35
    bounty = round(BASE_BOUNTY[params.targetQuality] * (0.75 + danger * 0.6) * budget_factor)
    leader = params.squad[0]
    op_id = "capture_" + to_base36(int(rng() * 1e15))

    return CaptureOperation(
        id=op_id, codename=params.codename, targetName=target.name,
        targetRegionId=params.targetRegionId, targetRegionName=params.targetRegionName,
        targetQuality=params.targetQuality, upfrontCost=params.budget, bounty=bounty,
        leaderId=leader.id, leaderName=leader.name,
        squadIds=[c.id for c in params.squad], squadSize=len(params.squad),
        squadAvgSkill=_average(lambda c: c.skill, params.squad),
        squadAvgLoyalty=_average(lambda c: c.loyalty, params.squad),
        weeksTotal=CAPTURE_OPERATION_WEEKS, weeksRemaining=CAPTURE_OPERATION_WEEKS,
        status="outbound", raidsTriggered=0,
        captureChance=captureChanceFor(params.targetQuality, params.squad, params.targetRegionId, params.budget),
        routeDanger=danger,
    )"""

new = """def createCaptureOperation(params: CaptureDispatchParams | dict, random: RandomFn | None = None) -> CaptureOperation:  # noqa: N802
    # Accept dict for test compatibility
    if isinstance(params, dict):
        params = CaptureDispatchParams(**params)
    rng = random or _random.random
    danger = routeDanger(params.targetRegionId)
    target = generateCaptureTarget(params.targetRegionId, params.targetQuality, rng)
    budget_factor = 0.8 + min(1, params.budget / max(1, BASE_BOUNTY[params.targetQuality])) * 0.35
    bounty = round(BASE_BOUNTY[params.targetQuality] * (0.75 + danger * 0.6) * budget_factor)
    leader = params.squad[0]
    op_id = "capture_" + to_base36(int(rng() * 1e15))

    return CaptureOperation(
        id=op_id, codename=params.codename, targetName=target.name,
        targetRegionId=params.targetRegionId, targetRegionName=params.targetRegionName,
        targetQuality=params.targetQuality, upfrontCost=params.budget, bounty=bounty,
        leaderId=leader.id, leaderName=leader.name,
        squadIds=[c.id for c in params.squad], squadSize=len(params.squad),
        squadAvgSkill=_average(lambda c: c.skill, params.squad),
        squadAvgLoyalty=_average(lambda c: c.loyalty, params.squad),
        weeksTotal=CAPTURE_OPERATION_WEEKS, weeksRemaining=CAPTURE_OPERATION_WEEKS,
        status="outbound", raidsTriggered=0,
        captureChance=captureChanceFor(params.targetQuality, params.squad, params.targetRegionId, params.budget),
        routeDanger=danger,
    )"""

if old in content:
    content = content.replace(old, new)
    print('Replaced createCaptureOperation')
else:
    print('createCaptureOperation not found')

with open('emporium_core/engines/capture_ops.py', 'w', encoding='utf-8') as f:
    f.write(content)

print('Done')