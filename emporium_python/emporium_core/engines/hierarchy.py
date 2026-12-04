"""Syndicate hierarchy — port of ``src/hierarchyEngine.ts``."""

from __future__ import annotations

from dataclasses import replace

from emporium_core.game_types import CampaignState, Character


def promote_to_overseer(state: CampaignState, char_id: str) -> CampaignState:
    if not any(c.id == char_id for c in state.roster):
        return state
    new_roster = [replace(c, managerialRole="overseer") if c.id == char_id else c for c in state.roster]
    return replace(state, roster=new_roster)


def demote_from_overseer(state: CampaignState, char_id: str) -> CampaignState:
    new_roster = [replace(c, managerialRole="none") if c.id == char_id else c for c in state.roster]
    return replace(state, roster=new_roster)


def assign_overseer(state: CampaignState, overseer_id: str, subordinate_id: str) -> CampaignState:
    if overseer_id == subordinate_id:
        return state
    overseer = next((c for c in state.roster if c.id == overseer_id), None)
    if not overseer or overseer.managerialRole != "overseer":
        return state
    new_roster = [replace(c, managedBy=overseer_id) if c.id == subordinate_id else c for c in state.roster]
    return replace(state, roster=new_roster)


def remove_overseer_link(state: CampaignState, subordinate_id: str) -> CampaignState:
    new_roster = [replace(c, managedBy=None) if c.id == subordinate_id else c for c in state.roster]
    return replace(state, roster=new_roster)


def clear_all_subordinates(state: CampaignState, overseer_id: str) -> CampaignState:
    new_roster = [replace(c, managedBy=None) if c.managedBy == overseer_id else c for c in state.roster]
    return replace(state, roster=new_roster)


def get_subordinates(state: CampaignState, overseer_id: str) -> list[Character]:
    return [c for c in state.roster if c.managedBy == overseer_id]