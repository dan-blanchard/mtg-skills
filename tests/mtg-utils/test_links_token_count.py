"""The token count reads its links' facts through the shared pieces (ADR-0070's
amendments "the token count, slice 0: the machinery, and the rows that move
nothing", "slice 1: the small rows", "slice 2: the condition rows" and
"slice 3: the outcome rows").

The tests read the facts the slices turned on; a few also turn a fact a held
row keeps OFF back on for a real card by a test-local ``legacy.BODY`` (the row
deleted there only; the shipped table is untouched), to show what the row
holds. Each reads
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

from mtg_utils._analysis.links import bodies, impact, legacy, opened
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
        links = {tree.name: tuple(bodies.body_links(tree)) for tree in trees_for(card)}
    finally:
        legacy.BODY = saved
    # (a card that turns over is read a face at a time)
    monkeypatch.setattr(
        impact,
        "card_body_links",
        lambda one: tuple(link for tree in trees_for(one) for link in links[tree.name]),
    )
    return impact.bodies(card, impact.COMMANDER)


@pytest.mark.parametrize(
    ("name", "hand"),
    [
        # a cast elsewhere (A3; the owner's G70 for its reason), L1j deleted
        # in the token count's slice 1: "Create five 1/1 white Human creature
        # tokens. If this spell was cast from a graveyard, create ten of those
        # tokens instead." (Increasing Devotion, a sorcery of mana value 5,
        # 8.173 before): the cast counted is from the hand, so the ten never
        # come: 5 x 0.81727
        ("Increasing Devotion", 2.7669),  # repinned: hold's level (slice H)
        # an event's qualifier (the owner's G48), L48 added in the token
        # count's slice 1: "When this creature dies during combat, create
        # four 1/1 green Dog creature tokens." (Mongrel Pack, a creature of
        # mana value 4, 3.532 before): a one-shot, its four Dogs at the share
        # of seen copies cast (0.88310) and the one condition value:
        # 4 x 0.88310 x 0.70; repinned (packet bodies-1): made as it dies, on the
        # .4013 of copies seen that leave, x 1.135 for a four-drop with a death trigger:
        # 4 x .4555 x .70
        ("Mongrel Pack", 1.2758),
        # the same row on a link whose record already holds a condition, read
        # once: "3+ | At the beginning of combat on your turn, create a 2/1
        # red Klingon Warrior creature token with haste." (D-7 Battle Cruiser,
        # an artifact of mana value 2, 4.015 before): phase writes the station
        # tier as the trigger's EventTime (a state written on a trigger, G48;
        # a station tier is a condition, G53), the record places it on the
        # granting static (CR 722.2a), so the tier and the event are one
        # condition: every combat at the value once, no one-use cap (the
        # owner's ruling of 2026-12-09): 0.70 x 4.0147 (the cap read 0.6141)
        ("D-7 Battle Cruiser", 0.5720),  # one firing (decision 220)
        # an Equipment's trigger on its carrier (the owner's G73, reaching
        # G51: the one condition value), the word the shared whitelist gives
        # the other numbers, added in the token count's slice 1: "Whenever
        # equipped creature attacks, create a 1/1 white Kor Ally creature
        # token that's tapped and attacking." (Captain's Claws, an artifact of
        # mana value 2, 1.686 before, every attack in full): every attack at
        # the value, no one-use cap: 0.70 x 1.6862 (the cap read once in full,
        # 0.8773), 1.1803; since the token count's slice 5 only on the turns
        # you have a creature to carry it (the measured share, 0.8456
        # weighted by its uses): 1.1803 x 0.8456
        ("Captain's Claws", 0.9296),  # repinned: hold's level (slice H)
        # an activation restriction on a state (the owner's G52), L1b deleted
        # in the token count's slice 1: "{T}: Create a 2/2 black Zombie Druid
        # creature token. Activate only during your turn and only if a card
        # left your graveyard this turn." (Essence Anchor, an artifact of mana
        # value 3, 2.180 before): "during your turn" is a timing (no
        # condition), the card leaving your graveyard a state (the one
        # value): the use-rate table's every turn at the value, 0.70 x 2.1798
        # (the cap read 0.6084)
        ("Essence Anchor", 0.5023),  # one firing (decision 220)
        # the same on a creature's {T} ability: "{T}: Create a 4/4 white Angel
        # creature token with flying. Activate only if you have at least 7
        # life more than your starting life total and only as a sorcery."
        # (Speaker of the Heavens, a creature of mana value 1, 0.827 before):
        # "only as a sorcery" a timing, the life a state: every turn it can
        # tap at the value, 0.70 x 0.8271 (the cap read 0.4604)
        ("Speaker of the Heavens", 0.4196),  # one firing (decision 220)
        # the small "if you do" rows, deleted in the token count's slice 1:
        # a sacrifice naming a quality, a cost the board cannot price (the
        # owner's COST and G54: "what the board cannot price keeps the
        # condition value"; L1e): "At the beginning of your end step,
        # sacrifice a non-Demon creature. If you do, create a token that's a
        # copy of this creature." (Dreadfeast Demon, a creature of mana value
        # 7, 2.130 before): every end step at the value, 0.70 x 2.1305 (the
        # cap read 0.5774)
        ("Dreadfeast Demon", 0.3183),  # one firing (decision 220)
        # an option under a condition of its own (ONE-VALUE; L1f): "Kinship —
        # At the beginning of your upkeep, you may look at the top card of
        # your library. If it shares a creature type with this creature, you
        # may reveal it. If you do, create a 2/2 green Wolf creature token."
        # (Wolf-Skull Shaman, a creature of mana value 2, 1.926 before): every
        # upkeep at the value, 0.70 x 1.9255 (the cap read 0.4492)
        ("Wolf-Skull Shaman", 0.3777),  # one firing (decision 220)
        # an option phase could not parse, energy a supply the board does not
        # measure (COST; L1g): "{T}: You get {E}, then you may pay one or more
        # {E}. If you do, create an X/X black Aetherborn creature token"
        # (Aether Refinery, an artifact of mana value 6, 1.628 before): every
        # turn by the use-rate table at the value, 0.70 x 1.6283 (the cap read
        # 0.5498)
        ("Aether Refinery", 0.8367),  # its own act anew each time (mends-a)
        # another player's sacrifice, a state of the game (ONE-VALUE; L1w),
        # on an Equipment's trigger on its carrier (G73): the condition and
        # the carrier's word, the value once: "Whenever equipped creature
        # attacks, defending player sacrifices a creature of their choice. If
        # they do, you create a Walker token." (Gisa's Favorite Shovel, an
        # artifact of mana value 2, 1.686 on main): every attack at the value,
        # 0.70 x 1.6862, not 0.70 twice (0.8262; the cap read 0.6141), 1.1803;
        # since slice 5 at the carried share as Captain's Claws: x 0.8456
        ("Gisa's Favorite Shovel", 0.5720),  # one firing (decision 220)
        # G105 (no condition): "Whenever another nontoken creature you
        # control dies, exile it. If you do, create a token that's a copy of
        # that creature" (Hofri Ghostforge) keeps its reading, every death of
        # a nontoken creature of yours at the measured rate (held behind L1eg
        # until the blocked rows' slice priced the card that died as the
        # trigger's own object)
        ("Hofri Ghostforge", 0.5486),  # repinned: nontoken deaths (packet bodies-2)
        # the condition rows, deleted in the token count's slice 2 (ONE-VALUE,
        # COST): a plain condition on a one-shot, the one value (L1c):
        # "Then if you control three or more Deserts, create two 2/2 black
        # Zombie creature tokens." (Hour of Promise, a sorcery of mana value 5,
        # 1.635 before): 2 x 0.81727 x 0.70
        ("Hour of Promise", 0.7747),  # repinned: hold's level (slice H)
        # a kicker is the controller's own condition (CR 702.33d: a spell
        # whose controller declares the intention to pay its kicker cost "has
        # been 'kicked'"): "When Josu Vess enters, if he was kicked, create
        # eight 2/2 black Zombie Knight creature tokens with menace." (Josu
        # Vess, Lich Knight, a creature of mana value 4, 7.065 before): 8 x
        # 0.88311 x 0.70. Now read on the kicked casts alone, at no condition
        # value (a card cast for more is two ways): 0.4209.
        ("Josu Vess, Lich Knight", 0.4209),  # repinned: the kicked casts
        # a conditional repeating maker at the value, no one-use cap (the
        # owner's ruling of 2026-12-09, "Condition value, no one-use cap",
        # which departs for the token count from G55's ceiling): "At the
        # beginning of your end step, you lose 3 life and draw a card. Then if
        # your life total is 0 or less, create ten 1/1 red Officer creature
        # tokens." (Georgiou, Terran Emperor, a creature of mana value 6,
        # 22.261 before): every end step at the value, 0.70 x 22.2613 (slice
        # 0 pinned 5.785, G55's ceiling, counted once on the turn it arrives,
        # 10 x 0.82641 x 0.70: what the removal, mana and card-draw numbers
        # would read for such a link)
        ("Georgiou, Terran Emperor", 3.6459),  # one firing (decision 220)
        # "At the beginning of combat on your turn, if you control your
        # commander, create two 1/1 red Goblin creature tokens." (Siege-Gang
        # Lieutenant, a creature of mana value 4, 5.156 before): every combat
        # at the value, 0.70 x 5.1556 (the cap read 1.2364)
        ("Siege-Gang Lieutenant", 0.8776),  # one firing (decision 220)
        # a trigger at every player's step, L1a: "At the beginning of each
        # upkeep, if you control no Snakes, create a 1/1 black Snake creature
        # token with deathtouch." (Ophiomancer, a creature of mana value 3,
        # 2.722 before): every upkeep the token count counts (once a round)
        # at the value, 0.70 x 2.7216 (the cap read 0.6309); the owner's G46,
        # the count on every player's turn, is a later slice
        ("Ophiomancer", 0.4796),  # one firing (decision 220)
        # a payment the board does not price, L1d (COST: energy is not a
        # measured supply): "Whenever this creature attacks, you may pay
        # {E}{E}. If you do, create a 1/1 colorless Servo artifact creature
        # token." (Aether Chaser, a creature of mana value 2, 0.809 before):
        # every attack at the value, 0.70 x 0.8087 (the cap read 0.4492)
        ("Aether Chaser", 0.4761),  # repinned: hold's level (slice H)
        # another player's decision alone (``opponent_decides``), L1h:
        # "Whenever Acererak attacks, for each opponent, you create a 2/2
        # black Zombie creature token unless that player sacrifices a creature
        # of their choice." (Acererak the Archlich, a creature of mana value
        # 3, 0.7645 before, every attack): every attack at the value, 0.70 x
        # 0.7645 (the cap read 0.4381)
        ("Acererak the Archlich", 0.9991),  # one firing (decision 220)
        # a link both conditional and another player's reads the value once:
        # "Whenever an artifact or creature an opponent controls enters
        # untapped, they may tap that permanent. If they don't, you create a
        # 1/1 white Vampire creature token with lifelink." (Charismatic
        # Conqueror, a creature of mana value 2, 1.422 before): its token link
        # is the arm its condition gives (read at 1); every such entering at
        # the stated event rate at the value, not 0.70 twice: 0.70 x 1.4222
        # (the cap read 0.6432)
        ("Charismatic Conqueror", 0.5410),  # one firing (decision 220)
        # the carrier's word (G73) on a link a condition also gates, read
        # once: "Whenever equipped creature dies, if it was a Human, create a
        # 1/1 white Spirit creature token with flying." (Avacyn's Collar, an
        # artifact of mana value 1): every such death at the stated event
        # rate, at the value once, not twice (0.70 x 0.70 x 2.1334 = 1.0454): (before the hold's level; repinned after slice H)
        # 0.70 x 2.1334 (the cap read 0.6234), 1.4934; since slice 5 at the
        # carried share weighted by its uses, 0.8020: 1.4934 x 0.8020
        # (.5923 as one firing, decision 220), and the .24 of a Commander deck's
        # creatures that are Humans in place of the .70: .5923 / .70 x .24
        ("Avacyn's Collar", 0.2024),
        # the coordinator's G100 as revised: an X the caster chooses (CR
        # 107.3a) is the cast that pays it, as the removal number reads a
        # timed sweep's X (the arrival at the mana value plus X): "Gain control
        # of target creature with mana value X or less. If X is 5 or more,
        # create a token that's a copy of that creature." (Blue Sun's
        # Twilight, a sorcery of mana value 2, 0.867 before): the share of seen
        # copies of a sorcery of mana value 7 cast, no condition: 0.78801
        ("Blue Sun's Twilight", 0.6446),  # repinned: hold's level (slice H)
        # a quality of an opposing target, the one condition value (G100):
        # "Destroy target creature with flying. If that creature was blue or
        # black, create a 1/2 green Spider creature token with reach."
        # (Gloomwidow's Feast, an instant of mana value 4, 0.842 before):
        # 0.84163 x 0.70
        ("Gloomwidow's Feast", 0.4307),  # repinned: hold's level (slice H)
        # a check of the controller's own card, no condition, held behind L1z
        # (G100 as revised): "Return target creature card from your graveyard
        # to the battlefield. If it's an Elf, create two 1/1 green Elf Warrior
        # creature tokens." (Return Upon the Tide, a sorcery of mana value 5):
        # 2 x 0.81727, as before
        ("Return Upon the Tide", 1.1068),  # repinned: hold's level (slice H)
        # "Destroy target artifact. If you controlled that artifact, create
        # three 1/1 red Phyrexian Goblin creature tokens." (Gleeful
        # Demolition, a sorcery of mana value 1): 3 x 0.86051, as before
        ("Gleeful Demolition", 2.1808),  # repinned: hold's level (slice H)
        # a check of the controller's own card beside another condition, the
        # other at the value, once (G100): "Then if the gift was promised and
        # that creature isn't legendary, create a token that's a copy of that
        # creature" (Coiling Rebirth, a sorcery of mana value 5, 0.817
        # before): the gift is the controller's own condition, the check of
        # their own returned card none: 0.81727 x 0.70
        # W-D (G550): the gift is promised on every cast, a counted 1 in the
        # value's place; the legendary check is still none: 0.3874 / 0.70
        # counts3-b: a gifted card is promised on 0.6928 of the casts that can: x 0.5534
        ("Coiling Rebirth", 0.3834),
        # held behind L1cn by the coordinator's G103: "{T}: Put a card exiled
        # with this artifact into its owner's graveyard. If it's a land card,
        # create a Treasure token. If it's a nonland card, create a 2/2 black
        # Rogue creature token." (Currency Converter) keeps its reading, every
        # turn by the use-rate table, its condition and its "otherwise"
        # outcome both held (below)
        ("Currency Converter", 2.3249),  # repinned: hold's level (slice H)
        # an "instead" on a one-shot (R13, either/or outcomes' S8), L1l
        # deleted in the token count's slice 3: "Create six 1/1 white Kor
        # Soldier creature tokens. If this spell was kicked, create twelve of
        # those tokens instead." (Conqueror's Pledge, a sorcery of mana value
        # 5, 6.8651 before, the twelve at the value alone): the kicked twelve
        # at the value, the six at the rest, the kicker read once: 0.81727 x
        # (0.70 x 12 + 0.30 x 6)
        (
            "Conqueror's Pledge",
            3.4485,
        ),  # repinned: a card's ways to cast it: 6 x 0.5534 casts, 6 more on 0.0214
        # an "otherwise" (either/or outcomes' S5), L1n deleted in the token
        # count's slice 3: "If you control an Eldrazi Spawn, create three 0/1
        # colorless Eldrazi Spawn creature tokens. (...) Otherwise, create one
        # of those tokens." (Brood Birthing, a sorcery of mana value 2, 1.8211
        # before, the three at the value alone): 0.86717 x (0.70 x 3 + 0.30 x
        # 1)
        ("Brood Birthing", 1.6421),  # repinned: hold's level (slice H)
        # the arm an "otherwise" does not put under its condition, on a
        # repeating maker, at the rest of the condition's value each use (the
        # coordinator's G101): "At the beginning of that player's next end
        # step, you draw a card if they didn't attack you that turn.
        # Otherwise, create three 1/1 white Human Soldier creature tokens."
        # (Faramir, Prince of Ithilien, 7.7334 before, the three every end
        # step whole): 0.30 x 7.7334, the draw arm making no token
        ("Faramir, Prince of Ithilien", 1.6469),  # repinned: hold's level (slice H)
        # "create a tapped token that's a copy of this creature if seven or
        # more land cards are in your graveyard. Otherwise, create a tapped
        # 1/1 black Insect creature token with flying." (Scouring Swarm): one
        # token every land sacrificed either way, 0.70 x 1.3608 + 0.30 x
        # 1.3608, as before
        ("Scouring Swarm", 1.0345),  # repinned: hold's level (slice H)
        # a die's row at the faces it covers (either/or outcomes' S4, CR
        # 706.1a: "the die must have N equally likely outcomes"), L1o deleted
        # in the token count's slice 3: "When this creature enters, roll a
        # d20. 1—9 | Create a 1/1 red Goblin creature token. 10—19 | Create
        # two of those tokens. 20 | Create three of those tokens." (Swarming
        # Goblins, a creature of mana value 5, 2.5796 before, the three
        # whole): 0.85985 x (9/20 x 1 + 10/20 x 2 + 1/20 x 3)
        ("Swarming Goblins", 0.9320),  # repinned: hold's level (slice H)
        # "[0]: Roll a six-sided die. 1 or 2 — [+2], then create two 1/1 green
        # Squirrel creature tokens." (Comet, Stellar Pup, 5.5727 before, the
        # two every [0]): 2/6 x 5.5727
        ("Comet, Stellar Pup", 1.4372),  # repinned: hold's level (slice H)
        # a coin flip at a half (the owner's G56, CR 705.1: "two possible
        # outcomes of equal likelihood"), L1p deleted in the token count's
        # slice 3: "{1}, Sacrifice this artifact: Flip a coin. If you win the
        # flip, create a 5/5 colorless Djinn artifact creature token with
        # flying." (Bottle of Suleiman, an artifact of mana value 4, 0.8340
        # before): 0.83404 x 0.5
        ("Bottle of Suleiman", 0.3226),  # repinned: hold's level (slice H)
        # several flips at once, each at a half: "Whenever this creature
        # attacks, flip three coins. For each flip you win, create a 1/1 red
        # Goblin creature token that's tapped and attacking." (Goblin
        # Traprunner, 0.7118 before, one Goblin every attack): three flips,
        # 3 x 0.5 x 0.7118, UP: the count "for each flip you win" read as one
        # before
        ("Goblin Traprunner", 0.7579),  # repinned: hold's level (slice H)
        # a mode chosen at random at its share (either/or outcomes' S3), L1q
        # deleted in the token count's slice 3: "Whenever Cult of Skaro
        # attacks, choose one at random — (…) Sec — Create a 3/3 black Dalek
        # artifact creature token with menace." (Cult of Skaro, 0.7118 before,
        # the Dalek every attack): one of four modes, 0.7118 / 4
        ("Cult of Skaro", 0.1263),  # repinned: hold's level (slice H)
    ],
)
def test_the_token_count_reads_the_rows_deleted(name, hand, monkeypatch):
    """The rows the token count's slices deleted, read by the number with
    the table as it stands (ADR-0070's amendments "the token count, slice 1:
    the small rows" and "slice 2: the condition rows", with slice 2's fix
    round 1: no one-use cap): ``impact.bodies`` on the Commander board,
    inside a two-sided range around a hand value from the card's text and
    the board's inputs."""
    # Currency Converter's maker line is OPEN (``data/open_lines.json``): the rows
    # are read off the links, with no line taken out
    monkeypatch.setattr(opened, "open_rows", dict)
    got = impact.bodies(test_card(name), impact.COMMANDER)
    assert hand - TOLERANCE < got < hand + TOLERANCE


# invariant: the row's figure stands, though a turned card is now read a face at a time
def test_a_flip_with_no_share_is_held(monkeypatch):
    """L1pn, held by the coordinator's G102: "Whenever a nontoken creature you
    control enters, flip a coin until you lose a flip. For each flip you won,
    create a token that's a copy of that creature." (Mirror March, an
    enchantment of mana value 6) keeps its reading before, one copy every
    nontoken creature of yours entering at the measured rate (1.4195 on
    Commander). Mutation-proof: with L1pn deleted the record holds no share
    for the flips until a loss, the shared weighing takes the smaller
    outcome, and the lost flip makes nothing: 0."""
    got = impact.bodies(test_card("Mirror March"), impact.COMMANDER)
    assert (
        1.0685 - TOLERANCE < got < 1.0685 + TOLERANCE
    )  # nontoken creatures entering (turn_counts) over its turns, one won flip each
    loose = _bodies_without("Mirror March", frozenset({"L1pn"}), monkeypatch)
    assert loose == 0.0


# invariant: the row's figure stands, though a turned card is now read a face at a time
def test_currency_converter_is_held_whole(monkeypatch):
    """L1cn (the coordinator's G103) holds both the condition and the
    "otherwise" outcome the record reads on Currency Converter's Rogue ("If
    it's a land card, create a Treasure token. If it's a nonland card, create
    a 2/2 black Rogue creature token."): 2.4470 on Commander, as before.
    Mutation-proof: with L1cn deleted the Rogue would read the condition value
    and the rest of the "otherwise"'s value every use, 0.70 x 0.30 x 2.4470
    = 0.5139."""
    card = test_card("Currency Converter")
    (link,) = bodies.card_body_links(card)
    assert (link.conditional, link.branch) == (False, ())
    loose = _bodies_without("Currency Converter", frozenset({"L1cn"}), monkeypatch)
    assert (
        0.4882 - TOLERANCE < loose < 0.4882 + TOLERANCE
    )  # repinned: hold's level (slice H): range tightened to exclude the value before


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


def test_a_held_trigger_on_an_unrated_event_reads_its_stated_rate():
    """The REPEATING reading, which one firing is never above (the owner's
    decision 220; ``body_worth``'s ``held``): a link that carries "a condition"
    on a repeating trigger reads the value times its repeating reading at its
    stated event rate where the board measures none (``impact
    .repeat_reading``'s ``stated``). "Whenever equipped creature dies, if it
    was a Human, create a 1/1 white Spirit creature token with flying."
    (Avacyn's Collar, an artifact of mana value 1, 2.133 every such death at
    the stated event rate) is read once (``body_readings`` gives no second), and
    since the token count's slice 5 only on the turns you have a creature to carry
    it: 1.138 at the condition value of .70, 1.626 past it, x the .24 of a Commander
    deck's creatures that are Humans = .389. Mutation-proof: without the stated
    reading it would count once (.20)."""
    card = test_card("Avacyn's Collar")
    (link,) = bodies.card_body_links(card)
    assert (link.conditional, link.unpriced) == (True, (legacy.A_CONDITION,))
    assert impact.body_readings(card, link, impact.COMMANDER)[1] is None
    again = impact.body_worth(card, link, impact.COMMANDER, held=False)
    assert 0.36 < again < 0.42
    assert impact.bodies(card, impact.COMMANDER) < again


@pytest.mark.parametrize(
    ("name", "plain", "upgrade", "hand"),
    [
        # "At the beginning of your end step, create a tapped 1/1 black
        # Skeleton creature token. If a creature died this turn, create two of
        # those tokens instead." (Skeletal Swarming, an enchantment of mana
        # value 5, 4.5089 before, the two every end step at the value): the
        # plain Skeleton every end step in full (3.2207 (before the hold's level; repinned after slice H)), plus what the second
        # Skeleton adds at the value, 0.70 x (6.4413 (before the hold's level; repinned after slice H) - 3.2207) = 2.2544 (with
        # G55's ceiling it was 3.8043)
        (
            "Skeletal Swarming",
            2.2897,
            4.5794,
            2.9643,
        ),  # repinned (wave1-mends): a creature died on .2946 of own turns, not .70
        # "{1}, {T}: Create a 1/1 white Soldier creature token. Create five of
        # those tokens instead if you control artifacts named Crown of Empires
        # and Scepter of Empires." (Throne of Empires, an artifact of mana
        # value 4, 3.7269 before, the five every use at the value): the one
        # Soldier every use by the use-rate table in full (1.0648 (before the hold's level; repinned after slice H)), plus the
        # four more at the value, 0.70 x (5.3241 - 1.0648 (before the hold's level; repinned after slice H)) = 2.9815
        (
            "Throne of Empires",
            0.8238,
            4.1192,
            3.1306,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
        # "At the beginning of your upkeep, create a 1/1 white Spirit creature
        # token with flying. If you're the monarch, create a 4/4 white Angel
        # creature token with flying instead." (Court of Grace, an
        # enchantment of mana value 4): one token every upkeep either way, so
        # the upgrade adds none and the card reads the plain part, never
        # below it (G57: "A card never reads below what it does with no
        # condition met")
        (
            "Court of Grace",
            1.9911,
            1.9911,
            1.9911,
        ),  # repinned: hold's level (slice H): a hand product before; back-solved, no derivation
    ],
)
def test_an_instead_upgrade_on_a_repeating_maker(name, plain, upgrade, hand):
    """The owner's ruling G57: "A repeating ability with a better version
    "instead": the plain part in full, the ceiling on what the upgrade adds",
    with the token count's no one-use cap (the owner's ruling of 2026-12-09):
    ``impact.upgrade_worths`` over ``impact.body_readings``' one reading, so
    the add is read at its condition's value whole: plain + 0.70 x (upgrade
    - plain), each a link read every use with its condition taken off. L1l
    deleted in the token count's slice 3. "If a creature died this turn" is counted
    (``gates.died``)."""
    held = 0.2946 if name == "Skeletal Swarming" else 0.70
    assert abs(hand - (plain + held * (upgrade - plain))) < TOLERANCE
    got = impact.bodies(test_card(name), impact.COMMANDER)
    assert hand - TOLERANCE < got < hand + TOLERANCE


def test_an_instead_whose_check_l1z_reads_as_none_is_held(monkeypatch):
    """L1lz, held with L1z: "Whenever Krothuss attacks, create a tapped and
    attacking token that's a copy of another target attacking creature. If
    that creature is a Kraken, Leviathan, Octopus, or Serpent, create two of
    those tokens instead." (Krothuss, Lord of the Deep). The controller picks
    the attacker, so L1z reads the check as no condition (G100 as revised)
    and the two are read whole every attack: 2 x 0.76454 = 1.5291, as before.
    Mutation-proof: with L1lz deleted alone the one copy it replaces would be
    weighed at the rest of the value besides, 1.5291 + 0.30 x 0.76454 =
    1.7585, more than the two every attack the text can make."""
    name = "Runo Stromkirk // Krothuss, Lord of the Deep"
    got = impact.bodies(test_card(name), impact.COMMANDER)
    # were it Krothuss from its cast 1.1624 (hold's level, slice H); Runo turns where an
    # upkeep shows a creature card of six mana or more, about one time in twenty over
    # some four upkeeps: .205 of it
    assert 0.2383 - TOLERANCE < got < 0.2383 + TOLERANCE
    loose = _bodies_without(name, frozenset({"L1lz"}), monkeypatch)
    # 1.1624 + .80 x .5812 = 1.6274, the rest of a creature being one of the four types
    # (.20), at the same .205
    assert 0.3336 - TOLERANCE < loose < 0.3336 + TOLERANCE


def test_an_instead_of_two_tokens_weighs_both_arms():
    """ "Whenever a nontoken artifact you control enters, put a quest counter on this
    enchantment. Create a 1/1 colorless Borg artifact creature token. If this
    enchantment has six or more quest counters on it, create two of those tokens
    instead." (Conquest Mission, an enchantment of mana value 3; the "instead" typed
    since phase v0.148.0): 1.0192 artifacts entering a card (turn_events, its own sets)
    x .7 for "nontoken" = 0.7134 goings-off, one Borg at 0.30 and two at the condition
    value 0.70 (no count of its counters): 0.7134 x 1.7 = 1.2128."""
    got = impact.bodies(test_card("Conquest Mission"), impact.COMMANDER)
    assert 1.2128 - TOLERANCE < got < 1.2128 + TOLERANCE


def test_a_creature_given_up_as_it_resolves_is_capped_by_supply(monkeypatch):
    """``impact.paced`` on ``BodyLink.sacrifices`` (CREATURE-COST): "Whenever
    you attack, you may sacrifice another creature. When you do, choose two —
    • Create two 1/1 red and white Soldier creature tokens with haste that
    are tapped and attacking." (Caesar, Legion's Emperor). No card of the
    bulk reaches the cap on a measured board, so the on-curve Commander
    board with one other creature of yours and none arriving
    (``your_creatures`` 1, ``arrivals`` 0) gives one creature to give up: one
    use, two Soldiers. Mutation-proof: without the cap the test board reads
    more than two (2.8151)."""
    card = test_card("Caesar, Legion's Emperor")
    (link,) = bodies.card_body_links(card)
    assert (link.sacrifices, link.repeatable, link.unpriced) == (1, True, ())
    # your attack at its counted share: 2.02 Soldiers with a creature always there to give;
    # another beside Caesar is there on .43 to .85 of Commander's turns 4 to 12
    assert 2.02 * 0.68 < impact.bodies(card, impact.COMMANDER) < 2.02 * 0.76
    one = dataclasses.replace(
        impact.on_curve(impact.COMMANDER), your_creatures=1.0, arrivals=0.0
    )
    capped = impact.bodies(card, one)
    assert capped == pytest.approx(2.0)
    monkeypatch.setattr(impact, "paced", lambda count, *_a, **_k: count)
    uncapped = impact.bodies(card, one)
    assert uncapped > 2.5
    assert uncapped != pytest.approx(capped)


def test_an_activation_costs_creatures_are_capped_by_supply(monkeypatch):
    """``impact.paced`` on ``BodyLink.sacrifices`` for an activation cost's
    creatures (``deaths.creatures_sacrificed``, the one owner of an activation
    cost's creatures, CREATURE-COST; ADR-0070's amendment "the token count,
    slice 5"): "Sacrifice two creatures: Create a 3/1 red Beast creature token
    named Carnivore." (Tooth and Claw). The cap binds on no measured board,
    so the on-curve Commander board with two creatures of yours and none
    arriving (``your_creatures`` 2, ``arrivals`` 0) pays for one use at most: less
    where its spread of counts has no two. Mutation-proof: without the cap the test board reads more than
    one (1.7553)."""
    card = test_card("Tooth and Claw")
    (link,) = bodies.card_body_links(card)
    assert (link.sacrifices, link.repeatable, link.unpriced) == (2, True, ())
    # the review's figure .561: a use when two of yours are there, one Carnivore
    assert (
        0.5590 < impact.bodies(card, impact.COMMANDER) < 0.5630
    )  # repinned: two at once
    two = dataclasses.replace(
        impact.on_curve(impact.COMMANDER), your_creatures=2.0, arrivals=0.0
    )
    capped = impact.bodies(card, two)
    # the review's figure .959: the share of this board's spread that holds two
    assert capped == pytest.approx(0.959, abs=1e-3)
    monkeypatch.setattr(impact, "paced", lambda count, *_a, **_k: count)
    uncapped = impact.bodies(card, two)
    assert uncapped > 1.5
    assert uncapped != pytest.approx(capped)


@pytest.mark.parametrize(
    ("name", "before", "hand"),
    [
        # "At the beginning of your upkeep, put a spore counter on this
        # creature. Remove three spore counters from this creature: Create a
        # 1/1 green Saproling creature token." (Thallid, a creature of mana
        # value 1): a counter each upkeep from the turn after it arrives (CR
        # 500.1), so a token three upkeeps after each copy arrives and every
        # third after while it is out, 0.4363 tokens; its use rate from that
        # turn (the "other cost" row) reads fewer, 0.3120, and the smaller is
        # taken (``paced``), as the removal number reads Thorn Thallid
        ("Thallid", 0.9236, 0.2843),  # repinned: hold's level (slice H)
        # "Whenever you cast an artifact spell, you may put a charge counter
        # on this artifact. Remove three charge counters from this artifact:
        # Create a 3/3 colorless Golem artifact creature token." (Golem
        # Foundry, an artifact of mana value 3): a counter at the narrow cast
        # rate (0.192 in the round a copy arrives, 0.3093 a turn after,
        # measured on limited and carried to Commander, as the card-draw and
        # removal numbers carry it), three before a Golem. Repinned (G731, then the
        # sets that ask): about .24 artifacts a turn, three of them only in the
        # longest stays
        ("Golem Foundry", 1.0718, 0.005),
        # "Landfall — Whenever a land you control enters, you may put a quest
        # counter on this enchantment. Remove three quest counters from this
        # enchantment and sacrifice it: Create a 7/1 red Elemental creature
        # token with trample and haste. (...)" (Zektar Shrine Expedition, an
        # enchantment of mana value 2): once, on the turn the third landfall
        # after the cast comes (the measured land drops), while it is out
        (
            "Zektar Shrine Expedition",
            0.8171,
            0.2339,
        ),  # repinned: hold's level (slice H)
    ],
)
def test_a_cost_the_card_supplies_itself_is_a_delay(name, before, hand):
    """The owner's G85 ("All three, as first ruled"): a cost paid from what
    the card's own trigger makes (its own counters, tokens of a kind it
    makes, its own energy) is a delay read on the board's rates
    (``deaths.own_refill`` as ``BodyLink.counter_uses``; ``impact.refill_wait``
    and ``impact.counter_bound`` through ``use_turns`` and ``paced``), as the
    removal, mana and card-draw numbers read it (ADR-0070's amendment "the
    token count, slice 5"). Hand values on the Commander board from the
    board's raw inputs (``token-value-5/hand.py``). Mutation-proof: with the
    refill not read the card reads ``before``, main's reading."""
    card = test_card(name)
    (link,) = bodies.card_body_links(card)
    assert impact.refill_of(link) is not None
    got = impact.bodies(card, impact.COMMANDER)
    assert hand - TOLERANCE < got < hand + TOLERANCE
    plain = dataclasses.replace(link, counter_uses=None)
    unread = impact.body_worth(card, plain, impact.COMMANDER)
    assert before - TOLERANCE < unread < before + TOLERANCE


@pytest.mark.parametrize(
    ("name", "unread", "before", "hand"),
    [
        # "Whenever equipped creature attacks, create a 1/1 white Kor Ally
        # creature token that's tapped and attacking. Equip {1}" (Captain's
        # Claws, an artifact of mana value 2): only on the turns you have a
        # creature to carry it (CR 301.5a; ``Board.carried``, the measured
        # spread of your creature count by turn), each turn's share weighted by
        # its uses: 1.1803 x 0.8456
        (
            "Captain's Claws",
            {"hosted": None},
            1.0994,
            0.9296,
        ),  # repinned: hold's level (slice H)
        # "{1}, {T}, Tap an untapped creature you control: Create a 1/1 green
        # Saproling creature token." (Selesnya Evangel, a creature of mana
        # value 2): only on the turns you have another untapped creature to
        # tap (``Board.untapped_others``: two creatures or more, given one,
        # from the same spread), weighted by each turn's uses at the use-rate
        # row for its cost
        (
            "Selesnya Evangel",
            {"spends": ()},
            0.5491,
            0.3776,
        ),  # repinned: hold's level (slice H)
    ],
)
def test_the_measured_shares_of_a_carrier_and_others_to_tap(name, unread, before, hand):
    """``impact._share`` through ``impact.paced`` on a body link's ``hosted``
    and ``spends`` (``"tapped"``), as the removal number reads them
    (ADR-0070's amendment "the token count, slice 5"): the measured shares
    of turns an Equipment has a carrier and of turns other untapped creatures
    are there to tap. Hand values on the Commander board from the spread
    (``token-value-5/hand2.py``). Mutation-proof: with the fact taken away
    the card reads ``before``, main's reading."""
    card = test_card(name)
    (link,) = bodies.card_body_links(card)
    got = impact.bodies(card, impact.COMMANDER)
    assert hand - TOLERANCE < got < hand + TOLERANCE
    plain = dataclasses.replace(link, **unread)
    unread_value = impact.body_worth(card, plain, impact.COMMANDER)
    assert before - TOLERANCE < unread_value < before + TOLERANCE


@pytest.mark.parametrize(
    ("name", "main"),
    [
        # "{2}{R}, Sacrifice two Goblins: Create three 1/1 red Goblin creature
        # tokens." (Goblin Warrens): a sacrifice naming a type, every use at
        # the use-rate table, not one use (2.6073)
        # the review's figure: each use needs two creatures of yours on the board
        ("Goblin Warrens", 1.7074),  # repinned: its price at once
        # "{B}, Exile two creature cards from your graveyard: Create a 1/1
        # black Skeleton creature token. (...)" (Drudge Spell): a card of a
        # kind exiled from a graveyard, every use, not one use (0.8773)
        ("Drudge Spell", 1.3265),  # repinned: hold's level (slice H)
        # "{T}, Exert this creature: Create a 1/1 white Warrior creature token
        # with vigilance." (Steward of Solidarity): exert kept as another cost
        # (G88, "which rate": the token count keeps its present reading)
        ("Steward of Solidarity", 0.4788),  # repinned: hold's level (slice H)
    ],
)
def test_an_unmeasured_cost_and_exert_are_not_read(name, main):
    """The owner's "THE TOKEN COUNT'S UNMEASURED COSTS: MEASURE FIRST"
    (2026-12-10): an activation cost no measured input prices is not held to
    one use in the token count nor otherwise changed, and exert keeps its
    reading (ADR-0070's amendment "the token count, slice 5", part 3): each
    card reads main's number on the Commander board, which the slice's proof
    holds for every such card cell for cell."""
    got = impact.bodies(test_card(name), impact.COMMANDER)
    assert main - TOLERANCE < got < main + TOLERANCE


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
    assert (
        0.6826 < impact.body_worth(card, plain, impact.COMMANDER) < 0.6858
    )  # repinned: hold's level (slice H)


def test_a_condition_no_file_counts_is_one_firing():
    """A conditional repeating maker carries the word "a condition"; where no
    file counts its condition it goes off ONCE at the condition value (the
    owner's decision 220, which ended his ruling of 2026-12-09 for the count):
    Georgiou, Terran Emperor, ten tokens a firing, 7 x the .5208 of seen copies
    cast on Commander, where its repeating reading is 9.82."""
    card = test_card("Georgiou, Terran Emperor")
    (link,) = bodies.card_body_links(card)
    assert (link.conditional, link.unpriced, link.branch) == (
        True,
        (legacy.A_CONDITION,),
        (),
    )
    got = impact.body_worth(card, link, impact.COMMANDER)
    assert 3.64 < got < 3.65
    again = impact.body_worth(card, link, impact.COMMANDER, held=False)
    assert 9.8199 < again < 9.8224  # repinned: hold's level (slice H)


@pytest.mark.parametrize(
    ("name", "board", "spends", "before", "hand"),
    [
        # "Discard two cards: Create a 2/2 black Zombie creature token."
        # (Zombie Infestation, an enchantment of mana value 2): its use-rate
        # reading (1.3712 on Commander) or the spare cards you hold over the
        # turns it is out, two a use (1.4797 / 2), the smaller
        (
            "Zombie Infestation",
            "commander",
            (("discard", 2),),
            1.2771,
            0.6891,
        ),  # repinned: hold's level (slice H)
        # "Sacrifice two Mountains: Create two 1/1 red Goblin creature
        # tokens." (Ib Halfheart, Goblin Tactician, a creature of mana value
        # 4): on limited the lands past the five kept over the turns it is
        # out, two a use (0.9672 / 2, two tokens a use), under its use-rate
        # reading (0.6575 uses)
        (
            "Ib Halfheart, Goblin Tactician",
            "limited",
            (("lands", 2),),
            1.3283,
            0.9705,
        ),  # from the code
        # "At the beginning of each end step, you may pay 4 life. If you do,
        # create a number of 1/1 black Vampire Knight creature tokens with
        # lifelink equal to the number of cards you've drawn this turn."
        # (Elenda and Azor, a creature of mana value 6): a cost paid as the
        # trigger resolves (``terms.supplies_given``), the life above the
        # winners' lower quartile it finds as each copy arrives, four a use
        # (7.8405 / 4), under its once-a-turn reading (2.2261; the count read
        # as one)
        (
            "Elenda and Azor",
            "commander",
            (("life", 4),),
            1.7953,
            1.5808,
        ),  # X is the cards you drew that turn, counted (G592)
    ],
)
def test_a_cost_in_a_measured_supply_is_priced_by_it(name, board, spends, before, hand):
    """The owner's COST ruling ("A cost is priced by supply where the board
    measures it (...) spare cards to discard, life above the winners' lower
    quartile, (...) lands, (...) cards in the graveyard", "wherever the card
    writes it"): a body link's ``spends``, an activation cost's and those
    given up as it resolves, read through ``impact.paced`` and
    ``Board.supply``, as the removal number reads them on every board (ADR-0070's amendment "the token
    count, slice 6", part 1). Hand values from the board's raw supply and
    use-rate tables (``token-value-6/hand_p1.py``). Mutation-proof: with the
    supply taken away the card reads ``before``, main's reading."""
    card = test_card(name)
    (link,) = bodies.card_body_links(card)
    assert link.spends == spends
    on = impact.BOARDS[board]
    got = impact.bodies(card, on)
    assert hand - TOLERANCE < got < hand + TOLERANCE
    plain = dataclasses.replace(link, spends=())
    unread = impact.body_worth(card, plain, on)
    assert before - TOLERANCE < unread < before + TOLERANCE


def test_the_counters_a_card_enters_with_bound_without_binding():
    """The counters a card enters with bound a body link's uses through
    ``impact.counter_bound``, as in the removal number (ADR-0070's amendment
    "the token count, slice 6", part 1): "This creature enters with five
    +1/+1 counters on it. {1}, Remove a +1/+1 counter from this creature:
    Create a 1/1 colorless Pentavite artifact creature token with flying."
    (Pentavus). The five counters a copy
    cast brings are more uses than its use-rate reading gives, so the bound
    does not bind on any board (the whole-bulk proof: no card moves) and
    Pentavus reads main's 0.6206 on Commander; a bound of none reads 0."""
    card = test_card("Pentavus")
    (link,) = bodies.card_body_links(card)
    assert link.counter_uses == 5
    got = impact.bodies(card, impact.COMMANDER)
    assert 0.3411 < got < 0.3433  # repinned: hold's level (slice H)
    spent = dataclasses.replace(link, counter_uses=0)
    assert impact.body_worth(card, spent, impact.COMMANDER) == 0.0


@pytest.mark.parametrize(
    ("name", "once", "hand"),
    [
        # "At the beginning of each upkeep, create a 3/3 blue Serpent
        # creature token named Koma's Coil." (Koma, Cosmos Serpent): one on
        # each of the four players' upkeeps a round, three in the round it
        # arrives (its own upkeep has passed when it is cast in a main phase)
        ("Koma, Cosmos Serpent", 1.1746, 4.244),  # repinned: hold's level (slice H)
        # "At the beginning of each upkeep, create a 1/1 green Saproling
        # creature token." (Verdant Force): the same reading, with no
        # condition (the owner's ruling of 2026-12-11: "A step trigger of every
        # player's turn with NO condition is counted on each of those turns")
        ("Verdant Force", 1.1746, 4.244),  # repinned: hold's level (slice H)
    ],
)
def test_a_step_of_every_players_turn_comes_on_each_turn(name, once, hand):
    """The owner's G46 ("hold it until the token count reads a trigger's
    condition and the shared step count no longer counts the card's own
    upkeep on the turn it arrives"), built: a step trigger of every player's
    turn goes off on each of them (CR 500.1, 603.2b), through the shared
    count (``impact.step_turns``, ``impact.passed_step_share``), as the
    removal and card-draw numbers read it (ADR-0070's amendment "the token
    count, slice 6", part 2). Hand values from the board's arrival shares,
    reaches and stays (``token-value-6/hand_p2.py``). Mutation-proof: read on
    one player's turns once a round (``turns`` ``"one"``) the card reads
    ``once``, main's reading."""
    card = test_card(name)
    (link,) = bodies.card_body_links(card)
    assert (link.turns, link.once_a_round) == ("each", False)
    got = impact.bodies(card, impact.COMMANDER)
    assert hand - TOLERANCE < got < hand + TOLERANCE
    own = dataclasses.replace(link, turns="one")
    assert (
        once - TOLERANCE
        < impact.body_worth(card, own, impact.COMMANDER)
        < (once + TOLERANCE)
    )


def test_a_step_of_your_own_turn_is_unchanged():
    """ "At the beginning of your upkeep, you lose 1 life and create a 1/1
    black Faerie Rogue creature token with flying." (Bitterblossom): a step
    trigger on its controller's own turns reads one a round, as on main
    (3.1374 on Commander)."""
    card = test_card("Bitterblossom")
    (link,) = bodies.card_body_links(card)
    assert (link.turns, link.step) == ("", "Upkeep")
    got = impact.bodies(card, impact.COMMANDER)
    assert 2.9204 < got < 2.9241  # repinned: hold's level (slice H)


@pytest.mark.parametrize(
    ("name", "held", "built"),
    [
        # "At the beginning of each upkeep, if you control no Snakes, create a
        # 1/1 black Snake creature token with deathtouch." (Ophiomancer): its
        # own Snake keeps the next from coming
        ("Ophiomancer", 1.4483, 5.3136),  # repinned: hold's level (slice H)
        # "At the beginning of each upkeep, you may exile target creature
        # card from your graveyard. If you do, create a token that's a copy of
        # that card (...)" (Séance): a creature card from your graveyard every
        # turn, a supply no input measures
        ("Séance", 1.8455, 6.930),  # repinned: hold's level (slice H)
        # "At the beginning of each end step, you may pay 4 life. If you do,
        # create (...)" (Elenda and Azor): its life bound caps one turn's uses
        # before the shared count multiplies them
        ("Elenda and Azor", 1.5808, 6.323),  # X counted (G592)
        # "At the beginning of each combat, if this creature is untapped, any
        # opponent may tap an untapped creature they control. If they do, tap
        # this creature and create a 1/1 blue Fish creature token (...)"
        # (Reservoir Kraken): tapped, it stays so until its controller's
        # untap step (CR 502.3), so one Fish a round at most
        ("Reservoir Kraken", 1.2809, 5.1236),  # repinned: hold's level (slice H)
        # "At the beginning of each upkeep, if this enchantment is on the
        # battlefield, each player creates a 2/2 black Zombie creature token
        # with haste named Tombspawn for each creature card in their
        # graveyard. At the beginning of each end step (...), destroy all
        # tokens created with this enchantment." (Tombstone Stairwell): its
        # tokens do not stay, which the token count does not read
        ("Tombstone Stairwell", 2.6364, 9.9002),  # repinned: hold's level (slice H)
    ],
)
def test_a_step_trigger_that_would_read_more_than_its_text_is_held(name, held, built):
    """``BodyLink.once_a_round`` holds a step trigger of every player's turn at
    once a round where the count on each turn would read more than its text
    can make (ADR-0070's amendment "the token count, slice 6", part 2: held
    for the coordinator): a condition on your own board its tokens change, or
    a wait on giving up something of yours as it resolves. Built, its
    repeating reading (``held`` false) would be ``built`` on Commander."""
    card = test_card(name)
    (link,) = bodies.card_body_links(card)
    assert (link.turns, link.once_a_round) == ("each", True)
    got = impact.body_worth(card, link, impact.COMMANDER, held=False)
    assert held - TOLERANCE < got < held + TOLERANCE
    free = dataclasses.replace(link, once_a_round=False)
    assert (
        built - TOLERANCE
        < impact.body_worth(card, free, impact.COMMANDER, held=False)
        < (built + TOLERANCE)
    )


@pytest.mark.parametrize(
    ("name", "count_asks", "once", "built"),
    [
        # "At the beginning of each end step, if you gained 4 or more life
        # this turn, create a 4/4 white Angel creature token with flying."
        # (Angelic Accord): a condition on what happened this turn
        ("Angelic Accord", "", 1.8455, 7.382),  # repinned: hold's level (slice H)
        # "At the beginning of each end step, create X 1/1 black Rat creature
        # tokens (...), where X is the number of creatures that were exiled
        # under your opponents' control this turn." (Vren, the Relentless)
        (
            "Vren, the Relentless",
            "action_this_turn",
            # the same 1.8299 steps, .27 creatures of theirs dead on your own turn; the
            # same 7.3194, .215 on an average player's (repinned: known-top-b)
            0.4969,
            1.5721,
        ),
        # "At the beginning of each end step, create X 1/1 white Spirit
        # creature tokens with flying, where X is the number of tokens you
        # created this turn." (Thalisse, Reverent Medium)
        (
            "Thalisse, Reverent Medium",
            "action_this_turn",
            1.6335,
            6.5340,
        ),  # repinned: hold's level (slice H)
        # "At the beginning of each upkeep, if you lost life last turn,
        # create a 1/1 white Soldier creature token." (First Response): the
        # record's same kind (``LifeLost`` over the last turn), held at once
        # a round for the coordinator: its "last turn" is mostly another
        # player's
        ("First Response", "", 1.0926, 2.1308),  # life lost, either turn: .3 to .5
    ],
)
def test_a_this_turn_step_trigger_counts_once_a_round(name, count_asks, once, built):
    """The owner's ruling of 2026-12-11 ("Own turn only, until measured"): a
    step trigger of every player's turn whose condition asks what happened
    this turn (``Condition.asks`` ``action_this_turn``) or whose amount counts
    this turn's events (``BodyLink.count_asks``) keeps the once-a-round
    reading at the one condition value (``BodyLink.once_a_round``), main's
    number (ADR-0070's amendment "the token count, slice 6", fix round 1).
    Mutation-proof: counted on every player's turn it reads ``built`` on
    Commander."""
    card = test_card(name)
    (link,) = bodies.card_body_links(card)
    assert (link.turns, link.count_asks, link.once_a_round) == (
        "each",
        count_asks,
        True,
    )
    got = impact.body_worth(card, link, impact.COMMANDER, held=False)
    assert once - TOLERANCE < got < once + TOLERANCE
    each = dataclasses.replace(link, once_a_round=False)
    assert (
        built - TOLERANCE
        < impact.body_worth(card, each, impact.COMMANDER, held=False)
        < (built + TOLERANCE)
    )


@pytest.mark.parametrize(
    ("board", "once", "built"),
    [
        (impact.LIMITED, 1.6470, 3.2939),  # from the code
        (
            impact.BRAWL,
            1.4679,
            2.9357,
        ),  # repinned: Brawl length 8.225 (slice L)  ; repinned: hold's level (slice H)  ; repinned: hold's level (slice H)
        (impact.COMMANDER, 1.6335, 6.5340),  # repinned: hold's level (slice H)
    ],
)
def test_a_step_trigger_whose_target_is_this_turns_counts_once_a_round(
    board, once, built
):
    """ "At the beginning of each end step, create a token that's a copy of
    target creature token that entered the battlefield this turn."
    (Octomancer): its "this turn" is on the trigger's target
    (``EnteredThisTurn`` among the target filter's predicates), which the
    owner's ruling of 2026-12-11 reaches by the coordinator's G114: held at
    once a round, main's number on each board. Mutation-proof: counted on
    every player's turn it reads ``built``."""
    card = test_card("Octomancer")
    (link,) = bodies.card_body_links(card)
    assert (link.turns, link.conditional, link.once_a_round) == ("each", False, True)
    got = impact.bodies(card, board)
    assert once - TOLERANCE < got < once + TOLERANCE
    each = dataclasses.replace(link, once_a_round=False)
    assert built - TOLERANCE < impact.body_worth(card, each, board) < built + TOLERANCE


def test_a_sagas_later_chapter_comes_at_its_turn():
    """ "III — Create three tapped 1/1 white Spirit creature tokens with
    flying." (Oath of the Grey Host, a Saga of mana value 4): chapter III two
    of your turns after it enters (CR 715.3a, 715.3c), in the games that
    reach that turn (``impact.at_chapter`` through ``BodyLink.chapter``, as the
    removal and card-draw numbers read it; ADR-0070's amendment "the token
    count, slice 6", part 3): 3 x the arrival shares x the reach two turns on,
    2.0210 on Commander (``token-value-6/hand_p3.py``). Mutation-proof: at
    its arrival it reads main's 2.5018."""
    card = test_card("Oath of the Grey Host")
    (link,) = bodies.card_body_links(card)
    assert (link.chapter, link.read_ahead, link.count) == (3, False, 3)
    got = impact.bodies(card, impact.COMMANDER)
    assert 1.5621 < got < 1.5652  # repinned: hold's level (slice H)
    arrived = dataclasses.replace(link, chapter=0)
    assert (
        1.9343 < impact.body_worth(card, arrived, impact.COMMANDER) < 1.9374
    )  # repinned: hold's level (slice H)


def test_a_read_ahead_sagas_chapter_is_held_at_its_arrival():
    """ "Read ahead (...) III — Create a 4/4 red Dragon creature token with
    flying." (The Elder Dragon War): its controller may have it enter at a
    later chapter (CR 715.3b, 702.155a), which ``impact.at_chapter`` does not
    read, so the token count keeps the chapter at the Saga's arrival (held:
    ``BodyLink.read_ahead``), 0.8340 on Commander; read at its turn it would
    read 0.674."""
    card = test_card("The Elder Dragon War")
    (link,) = bodies.card_body_links(card)
    assert (link.chapter, link.read_ahead) == (3, True)
    got = impact.bodies(card, impact.COMMANDER)
    assert 0.6437 < got < 0.6468  # repinned: hold's level (slice H)
    timed = dataclasses.replace(link, read_ahead=False)
    assert (
        0.5197 < impact.body_worth(card, timed, impact.COMMANDER) < 0.5227
    )  # repinned: hold's level (slice H)
