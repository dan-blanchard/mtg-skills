"""The token count reads its links' facts through the shared pieces (ADR-0070's
amendments "the token count, slice 0: the machinery, and the rows that move
nothing", "slice 1: the small rows" and "slice 2: the condition rows").

The first tests turn a fact the table still holds ON for a real card by a
test-local ``legacy.BODY`` (the rows that hold it deleted here only; the shipped
table is untouched); the others read the facts the slices turned on. Each reads
the public entry ``impact.bodies(card, board)`` on the Commander board, inside a
two-sided range around a hand value worked from the card's text and the board's
inputs: the one condition value 0.70 (``Board.conditional``) and the share of
seen copies of the card cast over a game (``impact.cast_by`` at the card's mana
value and arrival class: a sorcery of mana value 2 0.86717, of 5 0.81727; a
creature of mana value 2 0.91892, of 5 0.85985, of 6 0.82641; another permanent
of mana value 4 0.83404, of 5 0.8337). These are the hand values the next
slices' reviews lean on.
"""

from __future__ import annotations

import dataclasses

import pytest

from mtg_utils._analysis.links import bodies, impact, legacy
from mtg_utils._card_ir.trees import trees_for
from mtg_utils.testkit import test_card

TOLERANCE = 0.002


def _bodies_without(
    name: str, deleted: frozenset[str], monkeypatch: pytest.MonkeyPatch
) -> float:
    """``impact.bodies`` of a card on the Commander board, its body links built
    afresh with the rows ``deleted`` (and the rows each is deleted with,
    ``legacy.deleted_with``) gone from ``legacy.BODY``."""
    drop = set().union(*(legacy.deleted_with(f, legacy.BODY) for f in deleted))
    table = tuple(d for d in legacy.BODY if d.flag not in drop)
    card = test_card(name)
    saved = legacy.BODY
    legacy.BODY = table
    try:
        links = tuple(
            link for tree in trees_for(card) for link in bodies.body_links(tree)
        )
    finally:
        legacy.BODY = saved
    monkeypatch.setattr(impact, "card_body_links", lambda _card: links)
    return impact.bodies(card, impact.COMMANDER)


@pytest.mark.parametrize(
    ("name", "deleted", "hand"),
    [
        # an "instead" on a one-shot (R13, either/or outcomes' S8): "Create six
        # 1/1 white Kor Soldier creature tokens. If this spell was kicked,
        # create twelve of those tokens instead." (Conqueror's Pledge, a
        # sorcery of mana value 5): the kicked twelve at the value, the six at
        # the rest, read once: 0.81727 x (0.70 x 12 + 0.30 x 6); with the
        # table as it stands, the twelve at the value alone (6.8651, below)
        ("Conqueror's Pledge", {"L1l"}, 8.3362),
        # an "otherwise" (S5): "If you control an Eldrazi Spawn, create three
        # 0/1 colorless Eldrazi Spawn creature tokens. (...) Otherwise, create
        # one of those tokens." (Brood Birthing, a sorcery of mana value 2):
        # 0.86717 x (0.70 x 3 + 0.30 x 1); with the table as it stands, the
        # three at the value alone (1.8211, below)
        ("Brood Birthing", {"L1n"}, 2.0812),
        # a die (S4, CR 706.1a): "When this creature enters, roll a d20. 1—9 |
        # Create a 1/1 red Goblin creature token. 10—19 | Create two of those
        # tokens. 20 | Create three of those tokens." (Swarming Goblins, a
        # creature of mana value 5): 0.85985 x (9/20 x 1 + 10/20 x 2 + 1/20 x 3)
        ("Swarming Goblins", {"L1o"}, 1.3758),
        # a coin flip (G56, CR 705.1): "{1}, Sacrifice this artifact: Flip a
        # coin. If you win the flip, create a 5/5 colorless Djinn artifact
        # creature token with flying." (Bottle of Suleiman, an artifact of
        # mana value 4): 0.83404 x 0.5
        ("Bottle of Suleiman", {"L1p"}, 0.4170),
    ],
)
def test_the_token_count_reads_a_fact_turned_on(name, deleted, hand, monkeypatch):
    """With the rows that hold a fact deleted in a test-local table, the token
    count reads it through the shared piece, at the hand value."""
    got = _bodies_without(name, frozenset(deleted), monkeypatch)
    assert hand - TOLERANCE < got < hand + TOLERANCE


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # a cast elsewhere (A3; the owner's G70 for its reason), L1j deleted
        # in the token count's slice 1: "Create five 1/1 white Human creature
        # tokens. If this spell was cast from a graveyard, create ten of those
        # tokens instead." (Increasing Devotion, a sorcery of mana value 5,
        # 8.173 before): the cast counted is from the hand, so the ten never
        # come: 5 x 0.81727
        ("Increasing Devotion", 4.0864),
        # an event's qualifier (the owner's G48), L48 added in the token
        # count's slice 1: "When this creature dies during combat, create
        # four 1/1 green Dog creature tokens." (Mongrel Pack, a creature of
        # mana value 4, 3.532 before): a one-shot, its four Dogs at the share
        # of seen copies cast (0.88310) and the one condition value:
        # 4 x 0.88310 x 0.70
        ("Mongrel Pack", 2.4727),
        # the same row on a link whose record already holds a condition, read
        # once: "3+ | At the beginning of combat on your turn, create a 2/1
        # red Klingon Warrior creature token with haste." (D-7 Battle Cruiser,
        # an artifact of mana value 2, 4.015 before): phase writes the station
        # tier as the trigger's EventTime (a state written on a trigger, G48;
        # a station tier is a condition, G53), the record places it on the
        # granting static (CR 721.2a), so the tier and the event are one
        # condition: 0.70 once, under the count-once ceiling (G55), counted
        # once on the turn it arrives (0.87725), smaller than every combat at
        # the value (0.70 x 4.0147 = 2.810): 0.87725 x 0.70
        ("D-7 Battle Cruiser", 0.6141),
        # an Equipment's trigger on its carrier (the owner's G73, reaching
        # G51: "the one condition value under the count-once ceiling"), the
        # word the shared whitelist gives the other numbers, added in the
        # token count's slice 1: "Whenever equipped creature attacks, create a
        # 1/1 white Kor Ally creature token that's tapped and attacking."
        # (Captain's Claws, an artifact of mana value 2, 1.686 before, every
        # attack in full): the smaller of once in full (0.87725, the share
        # of seen copies cast) and every attack at the value (0.70 x 1.6862 =
        # 1.1803)
        ("Captain's Claws", 0.8773),
        # an activation restriction on a state (the owner's G52), L1b deleted
        # in the token count's slice 1: "{T}: Create a 2/2 black Zombie Druid
        # creature token. Activate only during your turn and only if a card
        # left your graveyard this turn." (Essence Anchor, an artifact of mana
        # value 3, 2.180 before): "during your turn" is a timing (no
        # condition), the card leaving your graveyard a state (the one
        # value); the smaller of once (0.8691, the share of seen copies cast)
        # and the use-rate table's every turn at the value (0.70 x 2.1798 =
        # 1.5259): 0.8691 x 0.70
        ("Essence Anchor", 0.6084),
        # the same on a creature's {T} ability: "{T}: Create a 4/4 white Angel
        # creature token with flying. Activate only if you have at least 7
        # life more than your starting life total and only as a sorcery."
        # (Speaker of the Heavens, a creature of mana value 1, 0.827 before):
        # "only as a sorcery" a timing, the life a state; once on the first
        # turn it can tap after it arrives (summoning sickness, CR 302.6:
        # ``impact.once_after``, 0.65769) at the value, smaller than every
        # turn at the value (0.70 x 0.8271 = 0.5790): 0.65769 x 0.70
        ("Speaker of the Heavens", 0.4604),
        # the small "if you do" rows, deleted in the token count's slice 1:
        # a sacrifice naming a quality, a cost the board cannot price (the
        # owner's COST and G54: "what the board cannot price keeps the
        # condition value"; L1e): "At the beginning of your end step,
        # sacrifice a non-Demon creature. If you do, create a token that's a
        # copy of this creature." (Dreadfeast Demon, a creature of mana value
        # 7, 2.130 before): once, on the turn it arrives (0.8248, the share of
        # seen copies cast), at the value, smaller than every end step at the
        # value (0.70 x 2.1305 = 1.4913): 0.8248 x 0.70
        ("Dreadfeast Demon", 0.5774),
        # an option under a condition of its own (ONE-VALUE; L1f): "Kinship —
        # At the beginning of your upkeep, you may look at the top card of
        # your library. If it shares a creature type with this creature, you
        # may reveal it. If you do, create a 2/2 green Wolf creature token."
        # (Wolf-Skull Shaman, a creature of mana value 2, 1.926 before): once,
        # on the first upkeep after it arrives (``impact.once_after``,
        # 0.64171), at the value: 0.64171 x 0.70
        ("Wolf-Skull Shaman", 0.4492),
        # an option phase could not parse, energy a supply the board does not
        # measure (COST; L1g): "{T}: You get {E}, then you may pay one or more
        # {E}. If you do, create an X/X black Aetherborn creature token"
        # (Aether Refinery, an artifact of mana value 6, 1.628 before): once
        # (0.7855) at the value: 0.7855 x 0.70
        ("Aether Refinery", 0.5498),
        # another player's sacrifice, a state of the game (ONE-VALUE; L1w),
        # on an Equipment's trigger on its carrier (G73): the condition and
        # the carrier's word, the value once: "Whenever equipped creature
        # attacks, defending player sacrifices a creature of their choice. If
        # they do, you create a Walker token." (Gisa's Favorite Shovel, an
        # artifact of mana value 2, 1.686 on main, 0.877 with the word alone):
        # 0.8773 x 0.70, not 0.70 twice (0.4298)
        ("Gisa's Favorite Shovel", 0.6141),
        # held behind L1eg by G105 (no condition): "Whenever another
        # nontoken creature you control dies, exile it. If you do, create a
        # token that's a copy of that creature" (Hofri Ghostforge) keeps its
        # reading, every death of a nontoken creature of yours at the measured
        # rate
        ("Hofri Ghostforge", 1.1405),
        # the condition rows, deleted in the token count's slice 2 (ONE-VALUE,
        # COST, G55): a plain condition on a one-shot, the one value (L1c):
        # "Then if you control three or more Deserts, create two 2/2 black
        # Zombie creature tokens." (Hour of Promise, a sorcery of mana value 5,
        # 1.635 before): 2 x 0.81727 x 0.70
        ("Hour of Promise", 1.1442),
        # a kicker is the controller's own condition (CR 702.33d: a spell
        # whose controller declares the intention to pay its kicker cost "has
        # been 'kicked'"): "When Josu Vess enters, if he was kicked, create
        # eight 2/2 black Zombie Knight creature tokens with menace." (Josu
        # Vess, Lich Knight, a creature of mana value 4, 7.065 before): 8 x
        # 0.88311 x 0.70
        ("Josu Vess, Lich Knight", 4.9454),
        # a conditional repeating maker, the count-once ceiling (the owner's
        # ruling G55's own example, 22.261 to 5.785): "At the beginning of
        # your end step, you lose 3 life and draw a card. Then if your life
        # total is 0 or less, create ten 1/1 red Officer creature tokens."
        # (Georgiou, Terran Emperor, a creature of mana value 6): counted once,
        # on the turn it arrives, 10 x 0.82641 x 0.70 = 5.785, smaller than
        # every end step at the value (0.70 x 22.261 = 15.583)
        ("Georgiou, Terran Emperor", 5.7849),
        # "At the beginning of combat on your turn, if you control your
        # commander, create two 1/1 red Goblin creature tokens." (Siege-Gang
        # Lieutenant, a creature of mana value 4, 5.156 before): once, on the
        # turn it arrives, 2 x 0.88311 x 0.70, smaller than every combat at
        # the value (0.70 x 5.156 = 3.609)
        ("Siege-Gang Lieutenant", 1.2364),
        # a trigger at every player's step, L1a: "At the beginning of each
        # upkeep, if you control no Snakes, create a 1/1 black Snake creature
        # token with deathtouch." (Ophiomancer, a creature of mana value 3,
        # 2.722 before): once (0.90128, the share of seen copies cast) at the
        # value, smaller than every upkeep at the value (0.70 x 2.7216 =
        # 1.9051); the owner's G46, the count on every player's turn, is a
        # later slice
        ("Ophiomancer", 0.6309),
        # a payment the board does not price, L1d (COST: energy is not a
        # measured supply): "Whenever this creature attacks, you may pay
        # {E}{E}. If you do, create a 1/1 colorless Servo artifact creature
        # token." (Aether Chaser, a creature of mana value 2, 0.809 before):
        # once, on its first attack after summoning sickness (CR 302.6:
        # ``impact.once_after``, 0.64171), at the value, smaller than every
        # attack at the value (0.70 x 0.8087 = 0.5661)
        ("Aether Chaser", 0.4492),
        # another player's decision alone (``opponent_decides``), L1h:
        # "Whenever Acererak attacks, for each opponent, you create a 2/2
        # black Zombie creature token unless that player sacrifices a creature
        # of their choice." (Acererak the Archlich, a creature of mana value
        # 3, 0.7645 before, every attack): once, on its first attack
        # (``impact.once_after``: 0.62582), at the value, smaller than every
        # attack at the value (0.70 x 0.7645 = 0.5352)
        ("Acererak the Archlich", 0.4381),
        # a link both conditional and another player's reads the value once:
        # "Whenever an artifact or creature an opponent controls enters
        # untapped, they may tap that permanent. If they don't, you create a
        # 1/1 white Vampire creature token with lifelink." (Charismatic
        # Conqueror, a creature of mana value 2, 1.422 before): its token link
        # is the arm its condition gives (read at 1); once (0.91892) at the
        # value, not 0.70 twice, smaller than every such entering at the
        # stated event rate at the value (0.70 x 1.4222 = 0.9956)
        ("Charismatic Conqueror", 0.6432),
        # the carrier's word (G73) on a link a condition also gates, read
        # once: "Whenever equipped creature dies, if it was a Human, create a
        # 1/1 white Spirit creature token with flying." (Avacyn's Collar, an
        # artifact of mana value 1, 0.8905 with the word alone): the smaller
        # of once and every such death at the stated event rate, each at the
        # value once, not twice (0.8905 x 0.70 x 0.70 = 0.4363): 0.70 x
        # min(0.89054, 2.1334)
        ("Avacyn's Collar", 0.6234),
        # the coordinator's G100 as revised: an X the caster chooses (CR
        # 107.3a) is the cast that pays it, as the removal number reads a
        # timed sweep's X (the arrival at the mana value plus X): "Gain control
        # of target creature with mana value X or less. If X is 5 or more,
        # create a token that's a copy of that creature." (Blue Sun's
        # Twilight, a sorcery of mana value 2, 0.867 before): the share of seen
        # copies of a sorcery of mana value 7 cast, no condition: 0.78801
        ("Blue Sun's Twilight", 0.7880),
        # a quality of an opposing target, the one condition value (G100):
        # "Destroy target creature with flying. If that creature was blue or
        # black, create a 1/2 green Spider creature token with reach."
        # (Gloomwidow's Feast, an instant of mana value 4, 0.842 before):
        # 0.84163 x 0.70
        ("Gloomwidow's Feast", 0.5891),
        # a check of the controller's own card, no condition, held behind L1z
        # (G100 as revised): "Return target creature card from your graveyard
        # to the battlefield. If it's an Elf, create two 1/1 green Elf Warrior
        # creature tokens." (Return Upon the Tide, a sorcery of mana value 5):
        # 2 x 0.81727, as before
        ("Return Upon the Tide", 1.6345),
        # "Destroy target artifact. If you controlled that artifact, create
        # three 1/1 red Phyrexian Goblin creature tokens." (Gleeful
        # Demolition, a sorcery of mana value 1): 3 x 0.86051, as before
        ("Gleeful Demolition", 2.5815),
        # a check of the controller's own card beside another condition, the
        # other at the value, once (G100): "Then if the gift was promised and
        # that creature isn't legendary, create a token that's a copy of that
        # creature" (Coiling Rebirth, a sorcery of mana value 5, 0.817
        # before): the gift is the controller's own condition, the check of
        # their own returned card none: 0.81727 x 0.70
        ("Coiling Rebirth", 0.5721),
        # held behind L1cn by the coordinator's G103: "{T}: Put a card exiled
        # with this artifact into its owner's graveyard. If it's a land card,
        # create a Treasure token. If it's a nonland card, create a 2/2 black
        # Rogue creature token." (Currency Converter) keeps its reading, every
        # turn by the use-rate table
        ("Currency Converter", 2.4470),
        # the outcome rows still stand (L1l, L1n), so a link in the arm a
        # condition gives reads that condition once, at the value, and the
        # other arm is not weighed yet (the next slice brings each to the
        # value above, and not below): "If this spell was kicked, create
        # twelve of those tokens instead." (Conqueror's Pledge): the better
        # link, the twelve at the value, 12 x 0.81727 x 0.70 (8.3362 once the
        # six are weighed at the rest)
        ("Conqueror's Pledge", 6.8651),
        # "If you control an Eldrazi Spawn, create three 0/1 colorless Eldrazi
        # Spawn creature tokens. (...) Otherwise, create one of those tokens."
        # (Brood Birthing): 3 x 0.86717 x 0.70 (2.0812 once the one is weighed
        # at the rest)
        ("Brood Birthing", 1.8211),
        # "At the beginning of your end step, create a tapped 1/1 black
        # Skeleton creature token. If a creature died this turn, create two of
        # those tokens instead." (Skeletal Swarming, an enchantment of mana
        # value 5, 6.441 before): the plain Skeleton every end step (3.2207),
        # the better link while the "instead" is not weighed (the two at the
        # value under the ceiling, 2 x 0.8337 x 0.70 = 1.1672; 3.8043 once the
        # upgrade is read, G57)
        ("Skeletal Swarming", 3.2207),
    ],
)
def test_the_token_count_reads_the_rows_deleted(name, hand):
    """The rows the token count's slices deleted, read by the number with
    the table as it stands (ADR-0070's amendment "the token count, slice 1:
    the small rows"): ``impact.bodies`` on the Commander board, inside a
    two-sided range around a hand value from the card's text and the
    board's inputs."""
    got = impact.bodies(test_card(name), impact.COMMANDER)
    assert hand - TOLERANCE < got < hand + TOLERANCE


def test_an_equipment_trigger_on_its_carrier_carries_the_word():
    """``bodies._count_once_words``: a body link on an Equipment's trigger
    that watches only the creature it equips (``deaths.waits_for_its_carrier``,
    CR 301.5a: "The creature an Equipment is attached to is called the
    "equipped creature."") carries "a condition" with no condition of its own
    (G73); a creature's own trigger carries it only for a condition ("When
    this creature dies during combat" — Mongrel Pack: an event's qualifier,
    L48, so conditional, the one word)."""
    (claws,) = bodies.card_body_links(test_card("Captain's Claws"))
    assert (claws.conditional, claws.unpriced) == (False, (legacy.A_CONDITION,))
    (pack,) = bodies.card_body_links(test_card("Mongrel Pack"))
    assert (pack.conditional, pack.unpriced) == (True, (legacy.A_CONDITION,))


def test_a_held_trigger_on_an_unrated_event_has_its_stated_repeating_reading():
    """The count-once ceiling as the owner's decision of 2026-12-08 states it
    for the token count (no count-once reason beyond a condition): the
    smaller of once and the condition value times the token count's own
    repeating reading, at its stated event rate where the board measures
    none (``impact.repeat_reading``'s ``stated``). "Whenever equipped
    creature dies, if it was a Human, create a 1/1 white Spirit creature
    token with flying." (Avacyn's Collar, an artifact of mana value 1, 2.133
    every such death at the stated event rate): its condition ("if it was a
    Human", read since the token count's slice 2) and its carrier's word
    (G73) hold it, so its two readings are once at the value (0.70 x 0.89054,
    the share of seen copies cast) and every death at the value (0.70 x
    2.1334 = 1.4934), and the number is the smaller. Mutation-proof: with no
    repeating reading the second is ``None``."""
    card = test_card("Avacyn's Collar")
    (link,) = bodies.card_body_links(card)
    assert (link.conditional, link.unpriced) == (True, (legacy.A_CONDITION,))
    once, again = impact.body_readings(card, link, impact.COMMANDER)
    assert 0.6214 < once < 0.6254
    assert again is not None
    assert 1.4914 < again < 1.4954
    assert 0.6214 < impact.bodies(card, impact.COMMANDER) < 0.6254


def test_an_instead_upgrade_on_a_repeating_maker(monkeypatch):
    """The owner's ruling G57: "A repeating ability with a better version
    "instead": the plain part in full, the ceiling on what the upgrade adds."
    "At the beginning of your end step, create a tapped 1/1 black Skeleton
    creature token. If a creature died this turn, create two of those tokens
    instead." (Skeletal Swarming, an enchantment of mana value 5). With the
    table as it stands (the "instead" not weighed, L1l) the token count reads
    the better link, the plain Skeleton every end step (3.2207). With the
    "instead" read too: the plain Skeleton every end step in full (3.2207, the
    end step of each own turn the card is out), plus what the second Skeleton
    adds at the smaller of its two readings at the value: counted once, on
    the turn the card arrives (an end step trigger goes off that turn), 0.8337
    x 0.70 = 0.5836, against every end step at the value, 3.2207 x 0.70 =
    2.2545: 3.2207 + 0.5836 = 3.8043."""
    plain = impact.bodies(test_card("Skeletal Swarming"), impact.COMMANDER)
    assert 3.2187 < plain < 3.2227
    got = _bodies_without("Skeletal Swarming", frozenset({"L1l"}), monkeypatch)
    assert 3.8043 - TOLERANCE < got < 3.8043 + TOLERANCE


def test_a_group_whose_arm_holds_an_unparsed_clause_is_held(monkeypatch):
    """``impact.arms_held`` over ``bodies.body_arms_read``: a group whose arm
    holds a verb the token family reads, a clause phase left unparsed among
    them, and no counted link is read as before either/or outcomes' S8, the
    ability's best link at its own condition. "Whenever a nontoken artifact
    you control enters, put a quest counter on this enchantment. Create a 1/1
    colorless Borg artifact creature token. If this enchantment has six or
    more quest counters on it, create two of those tokens instead." (Conquest
    Mission, an enchantment of mana value 3): phase leaves the "create two of
    those tokens instead" unparsed, so the "instead" arm the condition gives
    holds no body link. Held, the plain Borg reads whole, as with the table
    as it stands (G57: never below what it does with no condition met), not
    at the rest of the condition's value (0.30 x 1.9004 = 0.5701)."""
    card = test_card("Conquest Mission")
    plain = impact.bodies(card, impact.COMMANDER)
    assert 1.8984 < plain < 1.9024
    got = _bodies_without("Conquest Mission", frozenset({"L1l"}), monkeypatch)
    assert 1.9004 - TOLERANCE < got < 1.9004 + TOLERANCE


def test_a_creature_given_up_as_it_resolves_is_capped_by_supply(monkeypatch):
    """``impact.paced`` on ``BodyLink.sacrifices`` (CREATURE-COST): "Whenever
    you attack, you may sacrifice another creature. When you do, choose two —
    • Create two 1/1 red and white Soldier creature tokens with haste that
    are tapped and attacking." (Caesar, Legion's Emperor). No card of the
    bulk reaches the cap on a measured board (Commander: 2.1653, uncapped), so
    a test board with one other creature of yours (``your_creatures`` 1) and none arriving
    (``your_creatures`` 1, ``arrivals`` 0) gives one creature to give up: one
    use, two Soldiers. Mutation-proof: without the cap the test board reads
    more than two."""
    card = test_card("Caesar, Legion's Emperor")
    (link,) = bodies.card_body_links(card)
    assert (link.sacrifices, link.repeatable, link.unpriced) == (1, True, ())
    assert 2.1633 < impact.bodies(card, impact.COMMANDER) < 2.1673
    one = dataclasses.replace(impact.COMMANDER, your_creatures=1.0, arrivals=0.0)
    assert 1.998 < impact.bodies(card, one) < 2.002
    monkeypatch.setattr(impact, "paced", lambda count, *_a, **_k: count)
    assert impact.bodies(card, one) > 2.002


def test_an_x_the_caster_pays_is_the_links_own_fact():
    """``BodyLink.x_needed`` (the coordinator's G100): "If X is 5 or more,
    create a token that's a copy of that creature." (Blue Sun's Twilight)
    carries the X its token waits for, and the record's condition on it is
    read as that fact (``terms.carried``), no condition; the same link with
    its X taken away reads the spell's own cast share (0.86717), so the X
    is what moves it."""
    card = test_card("Blue Sun's Twilight")
    (link,) = bodies.card_body_links(card)
    assert (link.x_needed, link.conditional, link.unpriced) == (5, False, ())
    plain = dataclasses.replace(link, x_needed=0)
    assert 0.8652 < impact.body_worth(card, plain, impact.COMMANDER) < 0.8692


def test_a_condition_reads_once_on_a_repeating_maker():
    """With the condition rows deleted (the token count's slice 2), a
    conditional repeating maker carries the word "a condition" and reads the
    smaller of once and its repeating reading, both at the value (Georgiou,
    Terran Emperor 22.261 to 5.785 on Commander, the owner's G55)."""
    card = test_card("Georgiou, Terran Emperor")
    (link,) = bodies.card_body_links(card)
    assert (link.conditional, link.unpriced, link.branch) == (
        True,
        (legacy.A_CONDITION,),
        (),
    )
    once, again = impact.body_readings(card, link, impact.COMMANDER)
    assert again is not None
    assert 5.7829 < once < 5.7869
    assert 15.5809 < again < 15.5849
