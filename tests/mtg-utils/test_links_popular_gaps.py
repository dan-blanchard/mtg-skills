"""Lines of often played cards nobody answered for (ADR-0070's amendment "the most
played lines nobody answered for"): real cards through each number's public entry, the
coverage row and the learned lines. Hand figures: the share of seen copies cast (the
card's own row of ``data/arrival.json``) times what the test says."""

from __future__ import annotations

from mtg_utils._analysis.links import ability_classes as ac
from mtg_utils._analysis.links import boost_impact as bi
from mtg_utils._analysis.links import draw_impact as di
from mtg_utils._analysis.links import families as fm
from mtg_utils._analysis.links import noncreature_impact as nc
from mtg_utils._analysis.links import takes_impact
from mtg_utils._analysis.links.boosts import card_boost_links
from mtg_utils._analysis.links.impact import BY_KIND as BOARDS
from mtg_utils._analysis.links.learned import learned_lines
from mtg_utils._analysis.links.mill import card_mill_links
from mtg_utils._analysis.links.prices import prices
from mtg_utils._analysis.links.takes import card_take_links
from mtg_utils._analysis.links.ways import card_casts
from mtg_utils._card_ir.crosswalk.reads import filter_predicates
from mtg_utils._card_ir.paid_costs import way_id
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

LIMITED = BOARDS["limited"]


def _silent(name: str) -> set[str]:
    """The effects of the card's lines nobody answers for."""
    lines = ac.classify(fm.card_row(test_card(name), LIMITED))
    return {effect for line in lines for effect in line.silent}


def _learned(name: str) -> dict[str, float]:
    return {line.kind: line.amount for line in learned_lines(test_card(name), LIMITED)}


# ── the Equipment on the creature a removal names ────────────────────────────────
def test_the_equipment_on_the_creature_goes_with_it():
    """Two in three copies are cast, at five mana round turn 6 or 7, where 8 to 9 in a
    hundred opponents have an Equipment (``data/noncreature_supply.json``)."""
    got = nc.permanents_removed(test_card("Light of Judgment"), LIMITED)
    assert 0.045 < got.theirs.kinds.artifact < 0.07
    assert nc.RIDES_ALONG in got.theirs.words
    assert nc.TIMED_FLOOR not in got.theirs.words
    assert not _silent("Light of Judgment")


# ── any number of your lands tapped for what follows ─────────────────────────────
def test_a_card_for_each_gate_tapped_counts_the_gates():
    """The decks that play Gates have .93 of them at the end of turn 5 and 1.09 at the
    end of turn 6 (``data/kinds_of_land.json``): one card a cast."""
    summit = test_card("Guild Summit")
    counted = [lk for lk in di.card_draw_links(summit) if lk.amount_kind == "counted"]
    assert [lk.amount_at for lk in counted] == [("yours:Subtype:Gate", 1)]
    got = di.cards_gained(summit, LIMITED)
    assert 0.8 < got < 1.25
    taps = _learned("Guild Summit")
    assert 0.7 < taps["SetTapState/Tap"] < 0.85
    assert not _silent("Guild Summit")


# ── a creature of yours exiled and cast again ────────────────────────────────────
def test_your_creature_cast_again_from_exile_is_an_event():
    """Nobody counts how often a creature of yours is blocked: once a copy cast."""
    assert 0.85 < _learned("Norin, Swift Survivalist")["CastFromZone"] < 1.0
    assert not _silent("Norin, Swift Survivalist")


# ── the event a replacement lets happen ──────────────────────────────────────────
def test_the_event_a_replacement_replaces_is_no_gain_of_its_line():
    """ "Instead you draw a card, then that creature connives": the card is the gain."""
    leader = test_card("Leader, Super-Genius")
    draws = next(f for f in fm.FAMILIES if f.name == "draw")
    words = {
        (link.verb, link.delivery): got["why"]
        for link, got in fm.link_rows(draws, leader, LIMITED)
    }
    assert words["Connive", "replacement"] == di.AS_IT_WOULD_HAVE
    assert not words["Draw", "replacement"]
    assert not _silent("Leader, Super-Genius")


# ── the second time a trigger resolves in a turn ─────────────────────────────────
def test_a_second_time_this_turn_is_the_counted_share_of_its_uses():
    """The creatures of yours that enter a turn past its first (``turn_counts.json``):
    a fifth to a third of them, of two to three a game."""
    assert 0.4 < _learned("Elrond, Lord of Rivendell")["RingTemptsYou"] < 0.6
    assert not _silent("Elrond, Lord of Rivendell")


# ── one more counter, by a trigger handed out ────────────────────────────────────
def test_a_handed_trigger_that_adds_a_counter_is_the_replacements_kind():
    assert _learned("Cursed Wombat")["replacement:AddCounter"] > 0
    assert not _silent("Cursed Wombat")
    # a counter put for another event is no one more counter
    assert not any(lk.one_more for lk in card_boost_links(test_card("Security Bypass")))


# ── counters its own ability takes off at a price ────────────────────────────────
def test_a_creature_that_pays_with_its_counters_grows_and_pays():
    """Experiment One evolves as Cloudfin Raptor does, saves itself by two counters, and
    pays no more for it than the save brings."""
    one = test_card("Experiment One")
    (grown,) = [
        got["value"]
        for link, got in fm.link_rows(fm.by_name("boost"), one, LIMITED)
        if link.verb == "PutCounter"
    ]
    assert 1.0 < grown < 3.5
    ((_link, save),) = fm.link_rows(fm.by_name("protection"), one, LIMITED)
    saved = save["value"]
    (price,) = prices(one, LIMITED)
    assert price.count == 2
    assert 0 < -price.value <= saved * 1.001
    assert not _silent("Experiment One")
    # an effect that takes them off is no price: Undergrowth Champion stays unread
    assert bi.SPENT in bi.boosted(test_card("Undergrowth Champion"), LIMITED).words


# ── cleave ───────────────────────────────────────────────────────────────────────
def test_cleave_is_a_second_way_to_cast():
    """{1}{W} for an attacking creature, {5}{W} for any: more than the first alone (.55),
    never the two together (CR 702.148a)."""
    card = test_card("Fierce Retribution")
    plain, cleaved = card_casts(card)
    assert (plain.extra.mana, cleaved.extra.mana) == (0, 4)
    asked = [
        filter_predicates(tree.units[0].effects[0].node.target)
        for cast in (plain, cleaved)
        for tree in trees_for(
            {**card, "oracle_id": way_id(card["oracle_id"], cast.way)}
        )
    ]
    assert ["Attacking" in one for one in asked] == [True, False]
    row = fm.card_row(card, LIMITED)
    theirs = next(lk for lk in row["units"][0]["links"] if lk["side"] == "theirs")
    assert 0.56 < theirs["value"] < 0.75


# ── a creature held while a Saga stays ───────────────────────────────────────────
def test_a_saga_holds_what_it_took_until_its_last_chapter():
    """Three chapters: the ends of two own turns, a part of what a creature taken for
    good brings (CR 715.4)."""
    war = test_card("The Super Hero Civil War")
    (link,) = card_take_links(war)
    share = takes_impact.held_share(war, link, LIMITED, 5)
    assert 0.2 < share < 0.6
    got = takes_impact.creatures_taken(war, LIMITED)
    assert 0.4 < got.events < 0.8
    assert got.gone > 0


# ── a hone counter ───────────────────────────────────────────────────────────────
def test_a_hone_counter_raises_the_creature_its_equipment_is_on():
    """+1/+0 on one creature (CR 122.1j), where you have an Equipment: a sixth to a
    quarter of the turns, so well under the +1/+1 of the same event (Haazda Vigilante,
    1.9)."""
    dwalin = test_card("Dwalin, Weaponmaster")
    (link,) = card_boost_links(dwalin)
    assert (link.power, link.toughness, link.asks[0]) == (1, 0, "Subtype:Equipment")
    assert 0.1 < bi.link_boosted(link, dwalin, LIMITED).value < 0.8
    assert not _silent("Dwalin, Weaponmaster")


# ── the pile not taken ───────────────────────────────────────────────────────────
def test_the_pile_not_taken_goes_to_the_graveyard():
    """Five cards, the smaller pile taken: three milled, .6 of the copies cast at six
    mana."""
    curator = test_card("Curator of Destinies")
    (link,) = card_mill_links(curator)
    assert (link.count, link.keeps) == (5, 2)
    assert 1.6 < _learned("Curator of Destinies")["mill"] < 2.3
    assert not _silent("Curator of Destinies")
