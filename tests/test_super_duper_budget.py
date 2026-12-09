from fractions import Fraction
from math import lcm
import random

import pytest

from nba2k17_viewer.blacktop import BlacktopDraftSession
from nba2k17_viewer.team_ui import TeamWorkspace
from nba2k17_viewer.teams import DRAFT_KEYS, TIERS, TeamSession, bonus_odds, bonus_round_name, draft_odds, percentage_text, roll


@pytest.mark.parametrize(('role', 'percentages'), [
    ('starter', ('0.00000001', '0.000001', '0.00001', '0.001', '0.1', '5', '15', '45', '34.89888899', '0.0001')),
    ('backup', ('0.0000000001', '0.00000001', '0.000001', '0.0001', '0.01', '0.5', '5', '30', '64.4898979899', '0.000001')),
    ('bench', ('0.0000000000001', '0.00000000001', '0.000000001', '0.0000001', '0.00001', '0.0001', '0.1', '0.2', '99.6998898979899', '0.000000001')),
])
def test_requested_odds_and_tooltip(role, percentages):
    table = draft_odds('super_duper_budget', role)
    assert [tier for tier, _ in table] == list(TIERS)
    assert [chance * 100 for _, chance in table] == list(map(Fraction, percentages))
    assert sum(chance for _, chance in table) == 1
    tip = TeamWorkspace.odds_tooltip('super_duper_budget')
    assert 'Super Duper Budget Draft' in tip and 'Emerald round' in tip
    assert all(percentage_text(chance) in tip for _, chance in table)


def test_every_bonus_tier_has_an_exact_reachable_boundary():
    table = bonus_odds('super_duper_budget')
    assert [percentage_text(chance) for _, chance in table] == ['0.0001%', '0.001%', '0.01%', '0.1%', '1%', '98.8889%']
    assert sum(chance for _, chance in table) == 1
    assert bonus_round_name('super_duper_budget') == 'Emerald'
    scale = lcm(*(chance.denominator for _, chance in table))

    class Ticket:
        def __init__(self, value):
            self.value = value

        def randrange(self, total):
            assert total == scale
            return self.value

    offset = 0
    for tier, chance in table:
        width = int(chance * scale)
        assert roll(table, Ticket(offset)) == tier
        assert roll(table, Ticket(offset + width - 1)) == tier
        offset += width


@pytest.mark.parametrize('blacktop', [False, True])
def test_completed_draft_and_saved_bonus_pack(blacktop, tmp_path):
    rows = [dict(source_card_id=f'{position}-{tier}-{i}', name=f'{position}-{tier}-{i}',
                 position=position, secondary_position=None, tier=tier, has_roster_template=True)
            for position in ('PG', 'SG', 'SF', 'PF', 'C') for tier in TIERS for i in range(20)]
    session = BlacktopDraftSession(rows, random.Random(17)) if blacktop else TeamSession(rows, 'draft', random.Random(17))
    session.mode = 'super_duper_budget'
    keys = session.keys if blacktop else DRAFT_KEYS
    for key in keys[:-1]:
        pack = session.open_pack(key)
        assert len(pack) == 5
        session.pick(pack[0]['source_card_id'])
    bonus = session.open_pack('bonus')
    assert len(bonus) == 5 and all(row['tier'] in dict(bonus_odds(session.mode)) for row in bonus)
    restored = type(session).from_data(rows, session.data())
    assert restored.mode == session.mode and restored.open_pack('bonus') == bonus
