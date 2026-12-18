"""Tests for slot budgets vs the (soft) Command Zone template (band model, ADR-0024)."""

import pytest

from mtg_utils._analysis.budgets import (
    COMMANDER_TEMPLATE,
    CONSTRUCTED_TEMPLATE,
    CUBE_TEMPLATE,
    LIMITED_TEMPLATE,
    slot_budgets,
    template_for,
    template_of,
)
from mtg_utils._analysis.roles import (
    _ir_draws,
    protects,
    role_of,
)
from mtg_utils.card_ir import Ability, Card, Effect, Face
from mtg_utils.hydrated_deck import HydratedDeck
from mtg_utils.testkit import test_card, test_card_ir


def _text_only(name):
    """The real record for *name* with its ``oracle_id`` stripped (ADR-0056's
    missing-field rule). ``role_of`` reads a card with no ``oracle_id`` through the
    oracle-text fallback, not the signal path; these fixtures pin that fallback,
    so they must not resolve a concept tree."""
    record = test_card(name)
    record.pop("oracle_id", None)
    return record


FOREST = _text_only("Forest")
LLANOWAR = _text_only("Llanowar Elves")
# task #86: `removal` (the last regex-bearing built-in preset) flipped to a
# structural (signal_keys) view — needs a real oracle_id to resolve, same as
# `board-wipe`/WRATH below. `counterspell` was already structural (task #83).
test_card_ir("Murder")
MURDER = test_card("Murder")
test_card_ir("Counterspell")
COUNTERSPELL = test_card("Counterspell")
# task #83: board-wipe is now a structural view over the crosswalk `mass_removal`
# signal (theme_presets.py), which needs a real `oracle_id` to resolve (see
# `signal_keys_for`) — a hand-typed dict with no oracle_id can no longer be
# classified via the preset fallback `_matches_preset` reads in `role_of` /
# `slot_budgets`. Seed the crosswalk trees memo (test_card_ir, CI-safe via the
# committed snapshot) before pulling the real minimal Scryfall record.
test_card_ir("Wrath of God")
WRATH = test_card("Wrath of God")
# creature-edict is a task #83 structural view (concept-only, no regex arm
# left), so Fleshbag keeps its real oracle_id to resolve the crosswalk tree.
FLESHBAG = test_card("Fleshbag Marauder")
# Over-fire guard: a creature whose OWN "can't attack or block" is a drawback (keyed on
# "This creature", not "Enchanted creature") is not removal.
LUPINE = _text_only("Lupine Prototype")
# Over-fire guard: sacrifice as an activated COST (you choose to pay) is not an edict.
VISCERA = _text_only("Viscera Seer")


# The flat Command Zone lands row, for tests that only read other roles.
_BAND = (36, 38)


def test_a_top_heavy_deck_wants_ramp_beyond_the_band():
    """The ramp band rises one slot per two nonland cards at mana value five or
    more beyond fourteen per hundred cards: twenty-eight five-drops (the Eldrazi
    precons') lift it from 10-12 to 17-19; fourteen, or forty two-drops, move it
    nowhere; a 60-card deck is stated at eight."""
    from mtg_utils._analysis.budgets import top_end_ramp_shift

    slime = test_card("Acidic Slime")  # mana value five
    assert top_end_ramp_shift([slime] * 28) == 7
    assert top_end_ramp_shift([slime] * 14) == 0
    assert top_end_ramp_shift([test_card("Llanowar Elves")] * 40) == 0
    assert top_end_ramp_shift([slime] * 14, scale=0.6) == 3
    bands = slot_budgets([slime] * 28, deck_size=100, land_band=_BAND)
    assert (bands["ramp"]["min"], bands["ramp"]["max"]) == (17, 19)
    assert bands["ramp"]["top_end_shift"] == 7
    assert bands["card_draw"]["max"] == 12


def test_empty_deck_bands_scale_to_deck_size():
    b100 = slot_budgets([], deck_size=100, land_band=_BAND)
    assert b100["ramp"]["min"] == 10
    assert b100["ramp"]["max"] == 12
    assert b100["lands"]["min"] == 36
    assert b100["lands"]["max"] == 38
    b60 = slot_budgets([], deck_size=60, land_band=(22, 23))
    assert b60["ramp"]["min"] == 6  # round(10 * 0.6)
    assert b60["ramp"]["max"] == 7  # round(12 * 0.6)


def _rock(i):
    return {
        "name": f"Rock {i}",
        "type_line": "Artifact",
        "oracle_text": "{T}: Add {C}.",
        "produced_mana": ["C"],
    }


def test_lands_row_is_the_passed_band_never_a_rederivation():
    # ADR-0041 (finished): the "lands" row IS mana_audit's band. A re-derivation
    # from this call's own ramp tally over the passed records (12 rocks here would
    # once have derived [38, 41] on its own) no longer exists; the passed band is
    # the row, and omitting it is a TypeError, never a silently different band.
    records = [_rock(i) for i in range(12)]
    b = slot_budgets(records, deck_size=100, land_band=(50, 60))
    assert b["lands"]["min"] == 50
    assert b["lands"]["max"] == 60
    assert b["ramp"]["current"] == 12
    with pytest.raises(TypeError):
        slot_budgets(records, deck_size=100)  # type: ignore[call-arg]


def test_role_classification_folds_counterspells_into_interaction():
    assert "lands" in role_of(FOREST)
    assert "ramp" in role_of(LLANOWAR)
    assert "interaction" in role_of(MURDER)
    assert "interaction" in role_of(COUNTERSPELL)  # counterspell folds into interaction
    # Task #83: card-draw converted to a structural view (signal_keys +
    # concept, no patterns arm), which needs a real oracle_id to resolve —
    # the synthetic DIVINATION dict (no oracle_id) degrades to no-match,
    # same as any other structural-view preset against a synthetic
    # fixture. Route through the committed testkit snapshot instead.
    test_card_ir("Divination")
    assert "card_draw" in role_of(test_card("Divination"))
    assert "board_wipe" in role_of(WRATH)


def test_edicts_and_pacify_auras_count_as_interaction():
    # role_of is the universal coverage fallback, so forced-sacrifice (edicts) must
    # register as interaction. Fleshbag (creature-edict) was missed.
    test_card_ir("Fleshbag Marauder")  # seeds the crosswalk trees memo
    assert "interaction" in role_of(FLESHBAG)
    # Over-fire guards: a sacrifice COST (Viscera Seer) and a creature with a "can't
    # attack" DRAWBACK on itself (Lupine Prototype) are not removal.
    assert "interaction" not in role_of(VISCERA)
    assert "interaction" not in role_of(LUPINE)
    # Task #86 (the `removal` preset's structural-view flip) briefly dropped
    # pacify auras out of `interaction` — the 9-key signal_keys union
    # `removal` reads has no lane for "neutralizes a permanent without
    # destroying/exiling/countering/bouncing/fighting/-X'ing it" (Pacifism
    # structurally reads as `enchantments_matter`, not a removal-family
    # effect — correct routing, not a lane bug). Task #87 restores the
    # credit via the dedicated `pacify-aura` preset (signal_keys=
    # ("pacify_makers",)) — see roles.py's `_INTERACTION_PRESETS` comment.
    test_card_ir("Pacifism")  # seeds the crosswalk trees memo
    assert "interaction" in role_of(test_card("Pacifism"))
    test_card_ir("Arrest")
    assert "interaction" in role_of(test_card("Arrest"))
    # Over-fire guard (task #87): the "Rage"/"Vow" cycles pump the creature
    # they restrict (a combat ENABLER, not a neutralizer) — see
    # crosswalk_signals._pacify_aura_compensates's own docstring. (Cagemail:
    # "gets +2/+2 and can't attack" — no OTHER interaction-family signal
    # co-occurs, unlike Undying Rage's own self-return-to-hand bounce_tempo.)
    test_card_ir("Cagemail")
    assert "interaction" not in role_of(test_card("Cagemail"))


def test_interaction_excludes_infect_creatures_and_graveyard_recursion():
    # The interaction TEMPLATE role is "targeted removal + counterspells" (budgets
    # docstring). Two over-fires inflated it: (1) the creature-removal preset's
    # Fight/Infect/Wither KEYWORDS tagged static combat creatures (CR 702.90a infect is
    # a static combat ability, not spot removal); (2) the removal/bounce "return target
    # permanent ... hand" regexes matched graveyard recursion ("return target permanent
    # CARD from your graveyard"). Both must be excluded.
    blighted_agent = _text_only("Blighted Agent")
    swarmlord = _text_only("Phyrexian Swarmlord")
    unnatural_restoration = _text_only("Unnatural Restoration")
    assert "interaction" not in role_of(blighted_agent)
    assert "interaction" not in role_of(swarmlord)
    assert "interaction" not in role_of(unnatural_restoration)
    # Genuine targeted removal / bounce still counts. `removal`/`bounce` are
    # structural views (task #86 / task #83) — real testkit records.
    test_card_ir("Boomerang")  # seeds the crosswalk trees memo
    test_card_ir("Prey Upon")  # seeds the crosswalk trees memo
    assert "interaction" in role_of(MURDER)
    assert "interaction" in role_of(test_card("Boomerang"))
    assert "interaction" in role_of(test_card("Prey Upon"))


def test_protection_is_advisory_not_a_counted_role():
    # Counterspell counts as both interaction (template) AND protection (Tier-2 flag):
    # the `protects-board` preset protects() reads includes `counter_control`.
    assert protects(COUNTERSPELL) is True
    assert protects(MURDER) is False
    assert "protection" not in role_of(COUNTERSPELL)  # never a counted role


@pytest.mark.parametrize(
    "name",
    [
        # A protective keyword given to something else of yours (CR 702.11b
        # hexproof, 702.12b indestructible, 702.16b protection, 702.18a shroud).
        "Swiftfoot Boots",  # equipped creature
        "Avacyn, Angel of Hope",  # "other permanents you control"
        "Darksteel Forge",  # artifacts you control
        "Sterling Grove",  # other enchantments you control
        "Tamiyo's Safekeeping",  # target permanent you control
        "Apostle's Blessing",  # a ChooseOneOf branch's grant to the target
        "Boros Charm",  # one mode of three
        "Leyline of Sanctity",  # "You have hexproof" (CR 702.11c)
        "Shalai, Voice of Plenty",  # you, and other creatures you control
        # Saves for something else (CR 701.19a, 702.26b, 615.1).
        "Regenerate",
        "Teferi's Protection",
        "Fog",
        # Umbra armor shields the enchanted permanent (CR 702.89a).
        "Hyena Umbra",
        # Pillowfort: attack taxes, bans and limits on attacking you.
        "Ghostly Prison",
        "Silent Arbiter",
        "Crawlspace",
        # Redirect answers (CR 115.7) and counterspells (CR 701.6a).
        "Misdirection",
        "Deflecting Swat",
        "Counterspell",
        # Ledgered bridges: the protective clause is parked by phase.
        "Umbra Mystic",  # "Auras attached to permanents you control have umbra armor"
        "Dauntless Bodyguard",  # "The chosen creature gains indestructible"
        "Akiri, Fearless Voyager",
        "Blinding Powder",
        "Ajani Steadfast",  # its emblem's prevention shield
        "Emissary of Grudges",
        "Assault Suit",
        "Nick Fury, Spymaster",
        # Defensive neutralisers: damage an opponent's object would deal is
        # prevented (CR 615.1).
        "Resistance Fighter",
        "Kiora, the Crashing Wave",
        "Dovin, Hand of Control",
        # Our walk: an ability redirect, a back-referenced creature, umbra armor.
        "Reroute",
        "Doors of Durin",
        "Maze's Mantle",
        "Dog Umbra",
        "Estrid, the Masked",
        "Orzhov Advokist",
        "The Second Doctor",
        "Willie Lumpkin, Postman",
        # Spell thieves answer removal like a counterspell (Dan, 2026-10-08).
        "Commandeer",
        "Aethersnatch",
        "Perplexing Chimera",
        # A granted combat-damage prevention neutralising an attacker (CR 615.1).
        "Sokrates, Athenian Teacher",
        # Damage can't take your life below 1 (a replacement, CR 614.1a).
        "Angel's Grace",
        "Angel of Grace",
        "Gore Vassal",  # "regenerate it" — aimable at your own creature
    ],
)
def test_protection_protects_your_board_or_you(name):
    assert protects(test_card(name)) is True


@pytest.mark.parametrize(
    "name",
    [
        # Protects only itself — not your board.
        "Darksteel Reactor",
        "Carnage Tyrant",
        "Dragonlord Ojutai",  # "~ has hexproof as long as it's untapped"
        "Fleecemane Lion",  # monstrous: it has hexproof and indestructible
        "Thrun, the Last Troll",  # "{1}{G}: Regenerate ~"
        "Frenetic Efreet",  # its own coin-flip phase-out
        # "Prevent all damage that would be dealt by enchanted creature": a
        # pacifying Aura neutralises the creature, it doesn't protect yours.
        "Temporal Isolation",
        # A copy spell changes the COPY's targets, not an answer.
        "Twincast",
        "Murder",
        # Phasing out an opponent's creature indefinitely is removal.
        "Oubliette",
        # A shield over every player's objects alike protects no one's board.
        "Crumbling Sanctuary",
        "Plated Pegasus",
        # The keyword comes with animating the permanent, not shielding it.
        "Avalanche Caller",
        "Sylvan Awakening",
        "Kamahl, Heart of Krosa",
        "Wrenn and Realmbreaker",
        "Kamahl's Will",
        "Sparkshaper Visionary",
    ],
)
def test_protection_excludes_self_only_and_non_protection(name):
    assert protects(test_card(name)) is False


def test_protection_has_no_text_degrade():
    # A card the signal path can't see is not protection (unlike is_ramp, which
    # degrades to ramp_by_text): the signal path never guesses from text.
    synthetic = {
        "name": "Test Shield",
        "type_line": "Instant",
        "oracle_text": "Target creature you control gains indestructible until end "
        "of turn.",
    }
    assert protects(synthetic) is False


def test_current_counts_reflect_deck():
    # Task #83: see test_role_classification_folds_counterspells_into_interaction
    # for why DIVINATION routes through the testkit snapshot here.
    test_card_ir("Divination")
    b = slot_budgets(
        [FOREST, LLANOWAR, MURDER, test_card("Divination"), WRATH],
        deck_size=100,
        land_band=_BAND,
    )
    assert b["lands"]["current"] == 1
    assert b["ramp"]["current"] == 1
    assert b["card_draw"]["current"] == 1
    assert b["board_wipe"]["current"] == 1
    assert b["interaction"]["current"] >= 1


def test_deviation_signs_short_in_band_and_over():
    # 1 ramp source against a 10-12 band → short by 9.
    short = slot_budgets([LLANOWAR], deck_size=100, land_band=_BAND)
    assert short["ramp"]["deviation"] == -9
    assert short["ramp"]["remaining"] == 9
    # 12 ramp sources → in band → deviation 0, remaining 0.
    rocks = [
        {
            "name": f"Rock {i}",
            "type_line": "Artifact",
            "oracle_text": "{T}: Add {C}.",
            "produced_mana": ["C"],
        }
        for i in range(12)
    ]
    inband = slot_budgets(rocks, deck_size=100, land_band=_BAND)
    assert inband["ramp"]["deviation"] == 0
    assert inband["ramp"]["remaining"] == 0
    # 15 ramp sources → over the 12 ceiling → +3.
    over = slot_budgets(rocks + rocks[:3], deck_size=100, land_band=_BAND)
    assert over["ramp"]["deviation"] == 3


def test_shape_scales_control_interaction_up():
    flat = slot_budgets([], deck_size=100, land_band=_BAND, shape=None)
    control = slot_budgets([], deck_size=100, land_band=_BAND, shape="control")
    assert flat["interaction"]["max"] == 12
    assert control["interaction"]["min"] == 12
    assert control["interaction"]["max"] == 15
    # Aggro trims wraths.
    aggro = slot_budgets([], deck_size=100, land_band=_BAND, shape="aggro")
    assert aggro["board_wipe"]["max"] == 2


# ── card_draw via Card IR (ADR-0027, A3) ─────────────────────────────────────
# role_of resolves card_draw from the candidate's IR ``draw`` category when present
# (the ``_text_only`` fixtures above carry no oracle_id, so they exercise the
# preset fallback). These exercise the structured ``_ir_draws`` classifier directly.


def _ir(*abilities: Ability) -> Card:
    return Card(oracle_id="x", name="X", faces=(Face(name="X", abilities=abilities),))


def test_ir_draw_for_you_fills_card_draw():
    # Real projected IR: "Draw two cards" (Divination → draw/you) and an upkeep draw
    # (Phyrexian Arena → draw/you + lose_life/you) both fill it.
    assert _ir_draws(test_card_ir("Divination")) is True
    assert _ir_draws(test_card_ir("Phyrexian Arena")) is True
    # Symmetric "each player draws" (Howling Mine → draw/any) still fills your slot.
    assert _ir_draws(test_card_ir("Howling Mine")) is True
    # Connive (Ledger Shredder → connive) is card advantage too — its own IR category.
    assert _ir_draws(test_card_ir("Ledger Shredder")) is True


def test_ir_non_draw_and_opponent_draw_do_not_fill_card_draw():
    # Real projected IR: a damage spell (Lightning Bolt → damage/any) is not draw.
    assert _ir_draws(test_card_ir("Lightning Bolt")) is False
    # Logic probe (kept synthetic): a pure opponent-only draw (a giveaway, scope 'opp')
    # doesn't fill YOUR card_draw slot. No real card projects to a draw/opp effect —
    # phase attributes "target opponent draws" to scope 'you' (e.g. Master of the Feast),
    # so this pins the scope=='opp' branch of _ir_draws that real IR can't reach today.
    giveaway = _ir(
        Ability(kind="spell", effects=(Effect(category="draw", scope="opp"),))
    )
    assert _ir_draws(giveaway) is False


def test_role_of_unions_card_draw_preset_for_nested_draw_for_each():
    """task #93: ``_ir_draws`` only tags a whole-ability's DIRECT effect
    chain, so a ``draw_for_each`` reached only through a nested branch —
    Truth or Consequences' Will-of-the-council Vote branch ("For each
    truth vote, draw a card.") — never sets ``category="draw"`` on the
    compat IR at all, even though the crosswalk's ``card-draw`` preset
    (``card_draw_engine`` + ``draw_for_each`` since task #86) correctly
    fires. ``role_of`` must union the preset in unconditionally (not just
    as the no-IR fallback) so this class isn't budget-invisible. Since the
    shared effect walk reads a vote's ``per_choice_effect`` (CR 701.38a), the
    compat IR carries the draw too."""
    ir = test_card_ir("Truth or Consequences")
    assert _ir_draws(ir) is True
    assert "card_draw" in role_of(test_card("Truth or Consequences"))


# ── per-family templates ──────────────────────────────────────────────────────


def _creature(i, cmc):
    return {
        "name": f"Beast {i}",
        "type_line": "Creature — Beast",
        "oracle_text": "",
        "cmc": float(cmc),
    }


def test_template_default_is_the_commander_rows_with_labels():
    b = slot_budgets([], deck_size=100, land_band=_BAND)
    assert list(b) == ["lands", "ramp", "card_draw", "interaction", "board_wipe"]
    assert b["ramp"]["label"] == "Ramp"
    assert all(row["advisory"] is False for row in b.values())
    assert template_for("commander").base_size == 100


def test_constructed_template_is_its_own_bands_not_a_scaled_commander():
    b = slot_budgets(
        [], deck_size=60, land_band=(22, 24), template=CONSTRUCTED_TEMPLATE
    )
    assert list(b) == ["lands", "interaction", "card_draw", "creatures"]
    assert (b["interaction"]["min"], b["interaction"]["max"]) == (4, 12)
    assert "ramp" not in b
    assert "board_wipe" not in b
    assert b["lands"]["min"] == 22  # the passed band, never the template's
    assert b["creatures"]["advisory"] is True
    assert b["creatures"]["label"] == "Creatures (type line)"


def test_constructed_interaction_counts_a_sweeper_and_creatures_by_type_line():
    records = [WRATH, MURDER, COUNTERSPELL, _creature(1, 2), _creature(2, 3)]
    b = slot_budgets(
        records, deck_size=60, land_band=(22, 24), template=CONSTRUCTED_TEMPLATE
    )
    assert b["interaction"]["current"] == 3  # Wrath folds into interaction
    assert b["creatures"]["current"] == 2


def test_constructed_shape_bands_scale_by_archetype():
    aggro = slot_budgets(
        [],
        deck_size=60,
        land_band=(20, 22),
        shape="aggro",
        template=CONSTRUCTED_TEMPLATE,
    )
    control = slot_budgets(
        [],
        deck_size=60,
        land_band=(24, 26),
        shape="control",
        template=CONSTRUCTED_TEMPLATE,
    )
    assert aggro["creatures"]["min"] > control["creatures"]["max"]
    assert control["interaction"]["min"] > aggro["interaction"]["max"]


def test_limited_template_rows_and_curve_buckets():
    records = [_creature(i, 2) for i in range(5)] + [_creature(9, 6), MURDER]
    b = slot_budgets(
        records, deck_size=40, land_band=(16, 17), template=LIMITED_TEMPLATE
    )
    assert list(b) == [
        "lands",
        "creatures",
        "interaction",
        "two_drops",
        "three_drops",
        "six_plus",
    ]
    assert b["creatures"]["current"] == 6
    assert b["two_drops"]["current"] == 5
    assert b["six_plus"]["current"] == 1
    assert (b["creatures"]["min"], b["creatures"]["max"]) == (14, 17)
    assert b["interaction"]["current"] == 1


def test_cube_template_reports_creatures_and_caps_no_interaction():
    # A cube control deck: ten creatures and fourteen answers is a deck, where
    # the retail template calls it four creatures short and six answers over.
    records = [_creature(i, 2) for i in range(10)] + [MURDER] * 14
    retail = slot_budgets(
        records, deck_size=40, land_band=(16, 17), template=LIMITED_TEMPLATE
    )
    assert retail["creatures"]["deviation"] == -4
    assert retail["interaction"]["deviation"] == 6
    cube = slot_budgets(
        records, deck_size=40, land_band=(16, 17), template=CUBE_TEMPLATE
    )
    assert list(cube) == list(retail)
    assert cube["creatures"]["advisory"]
    assert (cube["creatures"]["min"], cube["creatures"]["max"]) == (14, 17)
    assert cube["interaction"]["deviation"] == 0
    assert cube["interaction"]["min"] == retail["interaction"]["min"]
    # The lands and curve rows are the retail ones.
    for row in ("lands", "two_drops", "three_drops", "six_plus"):
        assert cube[row] == retail[row]


def test_a_cube_pool_takes_the_cube_template():
    def deck(fmt="draft", **keys):
        return HydratedDeck.from_parsed(
            {
                "format": fmt,
                "cards": [],
                "pool": [{"name": "Murder", "quantity": 1}],
                **keys,
            },
            {"Murder": MURDER},
        )

    assert template_of(deck()) is LIMITED_TEMPLATE
    assert template_of(deck(pool_kind="cube")) is CUBE_TEMPLATE
    # Only a limited deck has a pool to be a cube's.
    assert template_of(deck("modern", pool_kind="cube")) is CONSTRUCTED_TEMPLATE


def test_template_scales_from_its_own_base_size():
    # An 80-card (Yorion) constructed deck scales 60-card bands by 4/3, not by 0.8
    # of a Commander deck.
    b = slot_budgets(
        [], deck_size=80, land_band=(29, 32), template=CONSTRUCTED_TEMPLATE
    )
    assert (b["interaction"]["min"], b["interaction"]["max"]) == (5, 16)


def test_template_fills_is_the_one_membership_read():
    assert CONSTRUCTED_TEMPLATE.fills("interaction", WRATH)
    assert CONSTRUCTED_TEMPLATE.fills("creatures", _creature(1, 2))
    assert not CONSTRUCTED_TEMPLATE.fills("creatures", MURDER)
    assert not CONSTRUCTED_TEMPLATE.fills("ramp", LLANOWAR)  # no such row


def test_unknown_family_fails_loud():
    with pytest.raises(ValueError, match="no template"):
        template_for("cube")


def test_competitive_brawl_is_measured_against_its_lands_alone():
    """Competitive Brawl is cEDH on Arena: the casual Commander role bands do
    not describe it (``Format.role_rows``; Dan's decision, 2026-11-28). Its
    template is the Commander one with only the land row, so no reader counts a
    list as over or short on ramp, card draw, interaction or board wipes. The
    other Commander-family formats keep every row."""

    def deck(fmt):
        return HydratedDeck.from_parsed(
            {"format": fmt, "cards": [{"name": "Murder", "quantity": 1}]},
            {"Murder": MURDER},
        )

    assert [row.key for row in template_of(deck("competitive_brawl")).rows] == ["lands"]
    for fmt in ("commander", "brawl", "historic_brawl"):
        assert template_of(deck(fmt)) is COMMANDER_TEMPLATE
    assert not template_of(deck("competitive_brawl")).fills("interaction", MURDER)


def test_on_commanders_board_the_interaction_row_is_a_floor_in_events():
    """Dan's decisions of 2026-11-28: in Commander the interaction row
    measures what the deck's removal is expected to do over a game against
    the board's floor (``COMMANDER.removal_floor``), with no ceiling. A board
    wipe counts for the creatures it takes, a counterspell for one, and the
    card fields keep their meaning:
    ``min`` is the cards held plus the single removal spells that would close
    the gap, ``max`` no ceiling."""
    from mtg_utils._analysis.budgets import NO_CEILING, events_row
    from mtg_utils._analysis.links.impact import COMMANDER
    from mtg_utils._analysis.roles import DeckMana, removals_a_game
    from mtg_utils.testkit import test_card

    on_board = DeckMana.of([], board=COMMANDER)
    wrath, blade, counter = (
        test_card("Wrath of God"),
        test_card("Doom Blade"),
        test_card("Counterspell"),
    )
    assert removals_a_game(wrath, COMMANDER) > 3 > removals_a_game(blade, COMMANDER)
    assert removals_a_game(counter, COMMANDER) == 1
    # Removal of a permanent that is no creature counts one; burn that can
    # also hit a planeswalker counts for the creatures it kills, no more.
    assert removals_a_game(test_card("Disenchant"), COMMANDER) == 1
    assert removals_a_game(test_card("Shock"), COMMANDER) < 1

    def row(cards):
        return slot_budgets(
            cards, deck_size=100, land_band=(36, 38), deck_mana=on_board
        )["interaction"]

    thin = row([blade, counter])
    assert events_row(thin)
    assert thin["events_floor"] == COMMANDER.removal_floor
    assert thin["events"] < 1
    assert thin["current"] == 2
    assert thin["deviation"] == -thin["remaining"] < 0
    assert thin["min"] == thin["current"] + thin["remaining"]
    assert thin["max"] == NO_CEILING
    # More removal is never over: forty kill spells meet the floor and trim nothing.
    full = row([blade] * 40)
    assert full["events"] >= COMMANDER.removal_floor
    assert full["deviation"] == 0
    # Past the floor an upgrade of a removal card may give its slot to the
    # plan (``min + 1`` at or under the cards held); at or under it, none may.
    assert full["min"] + 1 <= full["current"]
    assert thin["min"] + 1 > thin["current"]
    at_floor = next(
        row([blade] * n) for n in range(1, 60) if row([blade] * n)["deviation"] == 0
    )
    assert at_floor["min"] + 1 == at_floor["current"] + 1
    # ``min`` is the count at which one more cut leaves the deck short: at or
    # under the floor it is the deck's own count or more, so no trim for
    # another row takes its removal; past the floor it is under the count.
    assert at_floor["min"] == at_floor["current"]
    assert full["min"] < full["current"]
    # Shown rounded down, so a deck just under the floor never reads as at it.
    just_under = row([blade] * (at_floor["current"] - 1))
    assert just_under["deviation"] == -1
    assert just_under["events"] < just_under["events_floor"]
    # Removal that can also name a creature counts one, as Disenchant does.
    assert removals_a_game(test_card("Vindicate"), COMMANDER) == 1
    assert removals_a_game(test_card("Beast Within"), COMMANDER) == 1
    # A wipe closes the gap faster than a kill spell does.
    assert row([wrath, counter])["remaining"] < thin["remaining"]
    # With no measured board the row is the card-count band, as before.
    plain = slot_budgets([blade, counter], deck_size=100, land_band=(36, 38))
    assert not events_row(plain["interaction"])
    assert plain["interaction"]["max"] == 12


def test_a_printed_precon_against_the_stopgap_and_five():
    """The Commander floor's stopgap (Dan's ruling, 2026-12-03; ADR-0070; re-derived
    2026-12-18, decision 58): the floor sits where 22 of the 55 printed precons
    fall under it, as 22 fell under five when it was set. Abzan Armor's removal expected about 4.2
    removals a game (its ten removal cards' 22.41 times the 0.188 of a
    100-card deck a game sees, by hand at 6449f81b), past the stopgap with one
    to spare. Since Slaughter the Strong reads what real players lost to it
    (ADR-0070's amendment "a sweep that spares 'total power 4 or less' reads
    what real players lost", carried to Commander: 3.16 opposing creatures a
    game where a full sweep read 5.82), the ten read 19.75 (before the hold's level; repinned after slice H), about 3.71
    removals a game (before the hold's level; repinned after slice H): just under the
    stopgap, one card short; seven short of the old five."""
    from dataclasses import replace

    from mtg_utils._analysis.links.impact import COMMANDER
    from mtg_utils._analysis.roles import DeckMana, removals_a_game

    # The ten cards of the printed Abzan Armor precon (Tarkir: Dragonstorm
    # Commander) that the row counts toward its expected removals (an
    # interaction or board-wipe role), as the stopgap's script read them
    # (``~/mtg/tuner-work/cause-graph/impact/floor-stopgap/``).
    suite = []
    for name in (
        "Protector of the Wastes",
        "Tip the Scales",
        "Will of the Abzan",
        "Expel the Interlopers",
        "Anguished Unmaking",
        "Slaughter the Strong",
        "Swords to Plowshares",
        "Feed the Swarm",
        "Infernal Grasp",
        "Despark",
    ):
        suite.append(test_card(name))

    def row(board):
        return slot_budgets(
            suite,
            deck_size=100,
            land_band=(36, 38),
            deck_mana=DeckMana.of([], board=board),
        )["interaction"]

    now = row(COMMANDER)
    # The row's own reading, rounded down to a tenth, is the deck's events.
    events = (
        sum(removals_a_game(card, COMMANDER) for card in suite)
        * COMMANDER.cards_seen
        / 100
    )
    assert now["events"] == int(events * 10) / 10
    # LOGIC CHANGED: the Commander floor re-derived (decision 58): the ten read
    # 15.77, about 2.96 removals a game, which the floor of 2.87 now puts just
    # past (it was five cards short of 3.76): at the floor, no card short
    # (deviation -5 and min current + 5 before), and eleven short of the old five
    assert COMMANDER.removal_floor < events < 3.0
    assert now["current"] == len(suite)
    assert now["deviation"] == 0
    assert now["min"] == now["current"]
    # Under the old floor of five the same deck is shorter still.
    before = row(replace(COMMANDER, removal_floor=5.0))
    assert before["deviation"] == -11
    assert before["min"] == now["current"] + 11


def test_off_commander_a_card_added_counts_as_the_decks_own_removal_does():
    """On the Brawl board a kill spell removes about two thirds of a creature
    a game, so the cards short are counted at what the deck's removal is
    worth, never at one whole removal each: adding them reaches the floor."""
    from mtg_utils._analysis.links.impact import BRAWL
    from mtg_utils._analysis.roles import DeckMana

    on_board = DeckMana.of([], board=BRAWL)
    blade = test_card("Doom Blade")

    def row(n):
        return slot_budgets(
            [blade] * n, deck_size=60, land_band=(22, 24), deck_mana=on_board
        )["interaction"]

    thin = row(5)
    assert thin["remaining"] > 0
    assert row(5 + thin["remaining"])["deviation"] == 0
    assert row(5 + thin["remaining"] - 1)["deviation"] < 0
