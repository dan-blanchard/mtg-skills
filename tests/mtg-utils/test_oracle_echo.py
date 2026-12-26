"""Our grammar reads the plain sentences phase reads too, and writes what phase writes
(``_card_ir/oracle``). Over v0.148.0's pool: 13,101 abilities read by both, 12,862 the
same (``tools/box/oracle_run.py --echo``); here two real cards or more an arm."""

import json

import pytest

from mtg_utils._card_ir.oracle import assembly
from mtg_utils._card_ir.oracle.context import ParseContext
from mtg_utils._card_ir.oracle.oracle_effect import sequence
from mtg_utils._card_ir.oracle.walk import links, places
from mtg_utils.testkit import test_phase_records

#: Fields the words do not say: how a body is paid for and phase's own bookkeeping.
_ASIDE = {
    "kind",
    "description",
    "cost",
    "activation_restrictions",
    "target_prompt",
    "target_choice_timing",
    "sub_link",
}


def _said(node):
    if isinstance(node, dict):
        return {
            k: _said(v)
            for k, v in node.items()
            if k not in _ASIDE and v not in (None, False, [], {})
        }
    return [_said(v) for v in node] if isinstance(node, list) else node


def _both_first(name: str, starts: str) -> tuple[dict, dict]:
    """The first sentence alone, laid beside the bodies phase has for it."""
    for rec in test_phase_records(name):
        for place in places(rec):
            if starts in place.words and not place.behind:
                span, front, bodies = assembly._sentences(place)[0]
                ctx = assembly._context(place, list(links(place.head)), front)
                reads = assembly._reads(place, ctx, span)
                assert reads, place.words
                made = assembly.chained(reads)
                assert made is not None
                return _said(made), _said(_cut(bodies))
    raise AssertionError(f"{name} prints no {starts!r}")


def _cut(bodies: list[dict]) -> dict:
    """``bodies`` as a chain of their own."""
    *front, last = bodies
    chain = {**last, "sub_ability": None}
    for body in reversed(front):
        chain = {**body, "sub_ability": chain}
    return chain


def _both(name: str, starts: str) -> tuple[dict, dict]:
    for rec in test_phase_records(name):
        for place in places(rec):
            if starts in place.words and not place.behind:
                chain = list(links(place.head))
                ctx = assembly._context(place, chain, 0)
                reads = assembly._reads(place, ctx, (0, len(place.words)))
                assert reads, place.words
                made = assembly.chained(reads)
                assert made is not None
                return _said(made), _said(place.head)
    raise AssertionError(f"{name} prints no {starts!r}")


@pytest.mark.parametrize(
    ("name", "starts"),
    [
        ("Force Away", "Return target creature"),
        ("Sinkhole Surveyor", "Whenever ~ attacks"),
        ("Hamza, Might of the Yathan", "Whenever a creature you control is turned"),
        ("Nobody", "When ~ enters"),
        ("Llawan, Cephalid Empress", "When ~ enters"),
        ("Icy Prison", "When ~ enters"),
        ("Macabre Waltz", "Return up to two"),
        ("Kozilek's Return", "~ deals 2 damage"),
        ("Impact Tremors", "Whenever a creature"),
        ("Lightning Strike", "~ deals 3 damage"),
        ("Hero's Demise", "Destroy target"),
        ("Splinter, Aging Champion", "When ~ enters"),
        ("Mask of Memory", "Whenever equipped"),
        ("Take Out the Trash", "~ deals 3 damage"),
        ("Korvold, Fae-Cursed King", "Whenever you sacrifice"),
        ("Hunter's Talent", "At the beginning of your end step"),
        ("Nadier's Nightblade", "Whenever a token"),
        ("Sheltered Valley", "At the beginning of your upkeep"),
        ("Psemilla, Meletian Poet", "At the beginning of each combat"),
        ("Rowan's Talent", "Up to one target creature"),
        ("Nyx Weaver", "At the beginning of your upkeep"),
        ("Kolaghan, the Storm's Fury", "Whenever a Dragon"),
        ("Prairie Dog", "At the beginning of your end step"),
        ("Jet, Freedom Fighter", "When ~ dies"),
        ("Avenger of Zendikar", "Whenever a land"),
        ("Impaler Shrike", "Whenever ~ deals"),
        ("Motion Sickness", "When ~ enters"),
        ("Lead Astray", "Tap up to two"),
        ("Plan the Heist", "Surveil 3"),
        ("Ophiomancer", "At the beginning of each upkeep"),
        ("Emeria Angel", "Whenever a land"),
        ("Ancestral Recall", "Target player draws"),
        ("Bloodline Recollector // Ancestral Craving", "Target player draws"),
        ("Archive Trap", "Target opponent mills"),
        ("Bump in the Night", "Target opponent loses"),
        ("Aang's Iceberg", "When ~ enters"),
        ("Banisher Priest", "When ~ enters"),
        # "For each opponent, <one target of that player>"
        ("Bronzebeak Foragers", "When ~ enters"),
        ("Dismantling Wave", "For each opponent"),
        ("Enigma Thief", "When ~ enters"),
        ("Nils, Discipline Enforcer", "At the beginning of your end step"),
        # one instruction or another
        ("Highway Robbery", "You may discard"),
        ("Vision of Love", "You may sacrifice"),
        ("Lava Storm", "~ deals 2 damage"),
    ],
)
def test_a_plain_sentence_is_written_as_phase_writes_it(name, starts):
    ours, phases = _both(name, starts)
    assert json.dumps(ours, sort_keys=True) == json.dumps(phases, sort_keys=True)


@pytest.mark.parametrize(
    ("name", "starts"),
    [
        ("Sylvan Primordial", "When ~ enters"),
        ("Juvenile Mist Dragon", "When ~ enters"),
        ("Demonic Junker", "When ~ enters"),
    ],
)
def test_one_target_for_each_player_before_another_sentence(name, starts):
    ours, phases = _both_first(name, starts)
    assert "PlayerCount" in json.dumps(ours["multi_target"])
    assert json.dumps(ours, sort_keys=True) == json.dumps(phases, sort_keys=True)


def _read(words: str) -> sequence.Sentence | None:
    return sequence.sentence(ParseContext(), words)


EACH = "For each opponent, "


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("destroy target creature that player controls.", True),
        ("destroy up to one target creature that player controls.", True),
        # no target of that player's: how often it is done is another form of phase's
        ("draw a card.", False),
        ("destroy target creature.", False),
        ("destroy target creature you control.", False),
        ("destroy up to two target creatures that player controls.", False),
        ("you may destroy target creature that player controls.", False),
        ("destroy each creature that player controls.", False),
        # which of the two is done for each is not told
        ("destroy target creature that player controls and draw a card.", False),
        ("destroy target creature that player controls, then draw a card.", False),
    ],
)
def test_what_is_done_for_each_opponent(words, read):
    assert (_read(EACH + words) is not None) == read
    # every one but the "that player" of nobody is read without the head
    assert (_read(words) is None) == ("that player" in words)


@pytest.mark.parametrize(
    "words",
    [
        "For each of those creatures, destroy target creature that player controls.",
        "For each card in your hand, draw a card.",
    ],
)
def test_for_each_of_anything_else_is_not_read(words):
    assert _read(words) is None
    of_players = "For each player, " + words.partition(", ")[2]
    assert (_read(of_players) is None) == ("that player" not in words)


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("Draw a card or you gain 3 life.", True),
        ("You may sacrifice a land or discard a card.", True),
        # a target is chosen as the spell is cast, not as it is done
        ("Draw a card or destroy target creature.", False),
        ("Destroy target creature or draw a card.", False),
        ("Target player draws a card or you gain 3 life.", False),
        ("Each opponent discards a card or you gain 3 life.", False),
        ("Draw a card or you may gain 3 life.", False),
        ("Draw a card or you gain 3 life or you lose 3 life.", False),
        ("Draw a card or two.", False),
    ],
)
def test_one_instruction_or_another(words, read):
    said = _read(words)
    assert (said is not None) == read
    if said is not None:
        (only,) = said.clauses
        assert only.body.effect["type"] == "ChooseOneOf"
        assert only.body.optional == words.startswith("You may")


@pytest.mark.parametrize(
    ("words", "read"),
    [
        ("Draw a card and you gain 2 life or discard a card.", False),
        ("Draw a card, and you gain 2 life or discard a card.", False),
        ("Draw a card, you gain 2 life or discard a card.", False),
        ("Draw a card or you gain 2 life and discard a card.", False),
        ("Draw a card or you gain 2 life if you control an artifact.", False),
        ("Draw a card, then you gain 2 life or discard a card.", True),
        ("Draw a card or you gain 2 life, then discard a card.", True),
        ("If you control an artifact, draw a card or you gain 2 life.", True),
    ],
)
def test_what_a_choice_is_between_is_told_or_nothing_is_read(words, read):
    """Without the "or" each is read: it is the choice that is not told."""
    assert _read(words.replace(" or ", ", then ", 1)) is not None
    said = _read(words)
    assert (said is not None) == read
    if said is not None:
        kinds = [clause.body.effect["type"] for clause in said.clauses]
        assert kinds.count("ChooseOneOf") == 1


@pytest.mark.parametrize(
    "name", ["Contract Hero", "K'un-Lun Warrior", "Reckless Detective"]
)
def test_a_choice_of_two_costs_behind_an_event_is_not_read(name):
    """Phase types "you may sacrifice an artifact or discard a card" of a trigger as a
    cost to pay, and of a spell as a choice."""
    either = " or discard a card"
    every = [p for r in test_phase_records(name) for p in places(r) if p.trig]
    place = next(p for p in every if either in p.words)
    ctx = assembly._context(place, list(links(place.head)), 0)
    assert assembly._reads(place, ctx, (0, len(place.words))) is None
    assert _read("You may sacrifice an artifact or discard a card.") is not None


# ── Where X is an amount ─────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("name", "starts"),
    [
        ("Craterhoof Behemoth", "When ~ enters"),
        ("Pollen-Shield Hare // Hare Raising", "Target creature you control"),
        ("Elder of Laurels", "{3}{G}: Target creature"),
        ("Camaraderie", "You gain X life"),
        ("Life of the Party", "Whenever ~ attacks"),
    ],
)
def test_the_amount_behind_a_sentence_goes_where_its_x_stands(name, starts):
    ours, phases = _both_first(name, starts)
    assert json.dumps(ours, sort_keys=True) == json.dumps(phases, sort_keys=True)


@pytest.mark.parametrize(
    ("name", "starts"),
    [
        # objects, behind "where X is", "equal to" and "for each"
        ("Arabella, Abandoned Doll", "Whenever ~ attacks"),
        ("Armed Response", "~ deals damage"),
        ("Avenger of Zendikar", "When ~ enters"),
        ("Black Market Tycoon", "At the beginning of your upkeep"),
        # cards in a zone, all of them and by their kind, and in two zones
        ("Nightmarish End", "Target creature gets"),
        ("Liliana, Waker of the Dead", "Target creature gets"),
        ("Grist, the Hunger Tide", "Each opponent loses"),
        ("Ire of Kaminari", "~ deals damage"),
        ("Gerrard's Wisdom", "You gain 2 life"),
        ("Beacon Bolt", "~ deals damage"),
        ("Ral, Izzet Viceroy", "~ deals damage"),
        # colors
        ("Mondo Gecko", "Whenever ~ deals combat damage"),
        ("Luminollusk", "When ~ enters"),
        # its own size, what deals the damage, what the cost took
        ("Chameleon Colossus", "~ gets +X/+X"),
        ("Phenax, God of Deception", "Target player mills"),
        ("Abyssal Hunter", "~ deals damage"),
        ("Airdrop Condor", "~ deals damage"),
        ("Ayli, Eternal Pilgrim", "You gain life"),
        # the size of what the event or the instruction before named
        ("Doom Weaver", "When ~ dies"),
        ("South Wind Avatar", "Whenever another creature"),
        ("Trostani, Selesnya's Voice", "Whenever another creature"),
        ("Feed the Swarm", "Destroy target"),
        ("Murder Investigation", "When enchanted creature dies"),
        ("Endrek Sahr, Master Breeder", "Whenever you cast"),
        ("Xenagos, God of Revels", "At the beginning of combat"),
        ("Deliver from Chaos", "Exile target"),
        ("Nyla, Shirshu Sleuth", "When ~ enters"),
        # twice, and more than
        ("Nahiri, Heir of the Ancients", "~ deals damage"),
        ("Bosh, Iron Golem", "~ deals damage"),
        ("Focus Fire", "~ deals X damage"),
        # a base size, and how long it lasts in front of it
        ("Diminish", "Target creature has"),
        ("Flatline", "Creatures your opponents control"),
        ("Double Jump", "Put a flying counter"),
        ("Gold Rush", "Create a Treasure token"),
        # a token's quote
        ("Edgewall Pack", "When ~ enters"),
        ("Harried Spearguard", "When ~ dies"),
        # a Role, on what was named before and on a target
        ("Monstrous Rage", "Target creature gets"),
        ("Cursed Courtier", "When ~ enters"),
        ("Charmed Clothier", "When ~ enters"),
        # the controller of what was chosen
        ("Generous Gift", "Destroy target"),
        ("Beast Within", "Destroy target"),
        # what deals the damage: the object chosen before, the event's, one asked to
        ("Ambuscade", "Target creature you control"),
        ("Nature's Way", "Target creature you control"),
        ("Warstorm Surge", "Whenever a creature"),
        ("Champion of the Path", "Whenever another"),
        ("Igneous Elemental", "When ~ enters"),
        ("Goblin Arsonist", "When ~ dies"),
        # whom: a player chosen for it
        ("Goblin War Strike", "~ deals"),
        ("Feedback Bolt", "~ deals"),
        ("Abraded Bluffs", "When ~ enters"),
    ],
)
def test_an_amount_is_written_as_phase_writes_it(name, starts):
    ours, phases = _both(name, starts)
    assert json.dumps(ours, sort_keys=True) == json.dumps(phases, sort_keys=True)
