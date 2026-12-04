"""Parity tests for ``emporium_core.campaign.campaign_script`` — mirrors
``src/campaignScript.test.ts``."""
from __future__ import annotations


from emporium_core.campaign import campaign_script as cs


def _snapshot(week: int = 1, **over: object) -> cs.ScriptSnapshot:
    base: dict[str, object] = dict(
        week=week, funds=0, reputation=0, activeVenues=0,
        employees=0, dealsCompleted=0, isBankrupt=False,
    )
    base.update(over)
    return cs.ScriptSnapshot(**base)  # type: ignore[arg-type]


def test_money_is_formatted_in_bin_not_dollars() -> None:
    assert cs.formatMoney(125000) == "БИН125000"
    assert cs.formatSignedMoney(-1234) == "-БИН1234"
    assert cs.formatSignedMoney(500) == "+БИН500"
    assert cs.formatMoney(0.5) == "БИН0.50"
    assert cs.formatMoney(float("nan")) == "БИН—"


def test_four_acts_with_week_ranges() -> None:
    assert [a.id for a in cs.CAMPAIGN_ACTS] == ["founding", "expansion", "syndicate", "reckoning"]
    assert cs.CAMPAIGN_ACTS[0].weeks == (1, 30)
    assert cs.CAMPAIGN_ACTS[-1].weeks == (86, 100)
    # no gaps between acts
    for prev, nxt in zip(cs.CAMPAIGN_ACTS, cs.CAMPAIGN_ACTS[1:]):
        assert nxt.weeks[0] == prev.weeks[1] + 1


def test_act_for_week() -> None:
    assert cs.actForWeek(1).id == "founding"
    assert cs.actForWeek(30).id == "founding"
    assert cs.actForWeek(31).id == "expansion"
    assert cs.actForWeek(85).id == "syndicate"
    assert cs.actForWeek(86).id == "reckoning"
    assert cs.actForWeek(100).id == "reckoning"
    # beyond 100 clamps into the final act
    assert cs.actForWeek(150).id == "reckoning"
    assert cs.actForWeek(0).id == "founding"
    assert cs.actForWeek(float("nan")).id == "founding"


def test_founding_act_objectives() -> None:
    act = cs.actForWeek(5)
    ids = [o.id for o in act.objectives]
    assert ids == ["capital", "crew", "venues"]
    progress = cs.evaluateScript(_snapshot(week=5, funds=100_000, employees=3, activeVenues=1))
    assert not progress.actComplete
    assert progress.objectiveProgress == 0.0
    assert progress.weeksLeft == 25
    assert progress.completedActs == []


def test_act_complete_when_all_objectives_met() -> None:
    progress = cs.evaluateScript(
        _snapshot(week=10, funds=300_000, employees=6, activeVenues=2)
    )
    assert progress.actComplete is True
    assert progress.objectiveProgress == 1.0
    assert progress.weeksLeft == 20


def test_objective_percent_caps_at_100() -> None:
    progress = cs.evaluateScript(_snapshot(week=5, funds=900_000))
    capital = next(o for o in progress.objectives if o.objective.id == "capital")
    assert capital.done is True and capital.percent == 100


def test_previous_acts_count_completed_only_when_objectives_met() -> None:
    # in expansion with founding objectives unmet
    progress = cs.evaluateScript(_snapshot(week=40, funds=400_000, employees=1, activeVenues=1))
    assert progress.act.id == "expansion"
    assert progress.completedActs == []
    # founding objectives met -> counted
    progress2 = cs.evaluateScript(
        _snapshot(week=40, funds=500_000, employees=7, activeVenues=3, dealsCompleted=10)
    )
    assert progress2.completedActs == ["founding"]


def test_syndicate_act_reputation_objective() -> None:
    progress = cs.evaluateScript(_snapshot(week=70, reputation=75, funds=900_000))
    rep = next(o for o in progress.objectives if o.objective.id == "reputation")
    assert rep.done is True and rep.percent == 100


def test_final_act_week_objective_capped() -> None:
    act = cs.actForWeek(99)
    week_obj = next(o for o in act.objectives if o.id == "week")
    assert week_obj.target == 100
    progress = cs.evaluateScript(
        _snapshot(week=105, funds=2_000_000, reputation=80),
        week=105,
    )
    week_item = next(o for o in progress.objectives if o.objective.id == "week")
    assert week_item.done is True and week_item.percent == 100


def test_describe_act() -> None:
    assert cs.describeAct(cs.actForWeek(1)) == "Акт 1 · Учреждение"
    assert cs.describeAct(cs.actForWeek(90)) == "Акт 4 · Отчёт"


def test_beats_present_for_every_act() -> None:
    for act in cs.CAMPAIGN_ACTS:
        assert act.beat


def test_create_and_advance_campaign_script() -> None:
    script = cs.createCampaignScript(1)
    assert script.actId == "founding" and script.enteredWeek == 1
    script40 = cs.advanceCampaignScript(script, 40)
    assert script40.actId == "expansion" and script40.enteredWeek == 31
    # same act returns the same object
    assert cs.advanceCampaignScript(script40, 45) is script40


def test_normalize_campaign_script() -> None:
    # no stored script -> fresh for the week
    fresh = cs.normalizeCampaignScript(None, 40)
    assert fresh.actId == "expansion"
    # valid stored script is preserved
    stored = {"actId": "founding", "enteredWeek": 5}
    kept = cs.normalizeCampaignScript(stored, 20)
    assert kept.actId == "founding" and kept.enteredWeek == 5
    # stored act behind the week is advanced
    advanced = cs.normalizeCampaignScript(stored, 45)
    assert advanced.actId == "expansion" and advanced.enteredWeek == 31
    # unknown act id -> fresh
    assert cs.normalizeCampaignScript({"actId": "nope"}, 10).actId == "founding"
    # bad enteredWeek -> act default
    assert cs.normalizeCampaignScript({"actId": "founding", "enteredWeek": 0}, 10).enteredWeek == 1


def test_act_milestones() -> None:
    script = cs.CampaignScriptState(actId="founding", enteredWeek=1)
    # same act -> no milestones
    same = cs.getCampaignActMilestones(script, _snapshot(week=10))
    assert same.enteredAct is None and same.completedAct is None
    # transition with founding objectives met -> completedAct reported
    snapshot = _snapshot(week=31, funds=400_000, employees=7, activeVenues=2)
    milestone = cs.getCampaignActMilestones(script, snapshot)
    assert milestone.enteredAct is not None and milestone.enteredAct.id == "expansion"
    assert milestone.completedAct is not None and milestone.completedAct.id == "founding"
    # transition with objectives unmet -> no completion
    milestone2 = cs.getCampaignActMilestones(script, _snapshot(week=31, funds=10))
    assert milestone2.enteredAct is not None and milestone2.completedAct is None
