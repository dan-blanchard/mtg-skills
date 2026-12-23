"""Shared clause grammar (ADR-0038): the pure text->category-token parsing core.

The crosswalk recovery stage re-decorates ``ConceptNode``s with it. Extracted
verbatim from ``supplement.py`` in the two-emitter era (the old-IR supplement
re-tagged ``Effect.category`` with the same core until ADR-0039 step 7 deleted
that path), so the surviving consumer inherited the proven rules unchanged.
"""

from __future__ import annotations

import itertools
import re
from collections.abc import Iterator
from dataclasses import dataclass, replace
from typing import Literal

from mtg_utils._card_ir import _combinators as comb
from mtg_utils._card_ir.card_subtypes import ARTIFACT_TYPES, ENCHANTMENT_TYPES
from mtg_utils._card_ir.creature_types import CREATURE_TYPES
from mtg_utils._card_ir.parked_marks import (
    ManaAdder,
    ManaForm,
    ParkedMana,
    ParkedTokens,
)

# phase tags a line its OWN parser choked on with a diagnostic prefix
# ("Static pattern matched but line failed static parser: <LINE>"); strip it so the
# supplement re-parses the real clause underneath.
_FAILED_PREFIX = re.compile(r"^[^:]*\bline failed\b[^:]*:\s*", re.IGNORECASE)

# ── effect-clause grammar (a composed combinator parser, mirroring phase's
# oracle_dispatch → effect-chain → alt(verb-parsers); NOT a startswith chain). The
# parser consumes any leading trigger/timing/chapter/permission PREFIX, then matches
# the imperative verb at the cursor and yields its category. Built once at import. ──

# A leading clause that PRECEDES the imperative effect — consumed so dispatch lands on
# the verb (phase strips the trigger before parsing the effect the same way). A Saga
# "Chapter N —", a "When/Whenever/At/As … ," trigger/timing clause, "If … ," or a bare
# "you may"/"then" connective. ``opt(many(...))`` peels stacked prefixes.
_CHAPTER_PREFIX = comb.value(
    None, comb.seq3(comb.tag("chapter"), comb.take_until("—"), comb.tag("—"))
)
# An ABILITY WORD ("Ferocious — You gain 4 life", "Adamant — …", "Coven — …") is an
# italic flavour LABEL with no rules meaning (CR 207.2c) — consume it (+ the em-dash)
# so dispatch lands on the effect. Enumerated (a finite, closed set) so it can't eat a
# real clause that happens to contain "—". Any-condition word-words like "if"/"as
# long as" after the dash are peeled by the trigger/duration prefixes in turn.
_ABILITY_WORDS = {
    "adamant",
    "addendum",
    "alliance",
    "battalion",
    "bloodrush",
    "boast",
    # also em-dash-delimited KEYWORD labels (Kicker—Return …, Entwine—Sacrifice …,
    # Exhaust — {4}: …) — same "<label> — <effect/cost>" shape, strip the label.
    "kicker",
    "entwine",
    "exhaust",
    "morph",
    "blitz",
    "celebration",
    "channel",
    "chroma",
    "cohort",
    "constellation",
    "converge",
    "corrupted",
    "coven",
    "delirium",
    "descend",
    "domain",
    "eminence",
    "enrage",
    "fateful",
    "ferocious",
    "flurry",
    "formidable",
    "grandeur",
    "hellbent",
    "heroic",
    "imprint",
    "inspired",
    "join",
    "kinship",
    "landfall",
    "lieutenant",
    "magecraft",
    "metalcraft",
    "morbid",
    "pack",
    "parley",
    "radiance",
    "raid",
    "rally",
    "revolt",
    "secret",
    "spell",
    "strive",
    "sweep",
    "tempting",
    "threshold",
    "undergrowth",
    "valiant",
    "void",
    "will",
}
_ABILITY_WORD_PREFIX = comb.value(
    None,
    comb.seq3(comb.keyword(_ABILITY_WORDS), comb.take_until("—"), comb.tag("—")),
)


def _head(words: frozenset[str]) -> comb.Parser[tuple[str, str, str]]:
    """A clause's lead-in that opens on one of ``words`` and runs to its
    comma ("When ~ is turned face up,")."""
    return comb.seq3(comb.keyword(words), comb.take_until(","), comb.tag(","))


_TRIGGER_PREFIX = comb.value(
    None, _head(frozenset({"when", "whenever", "at", "as", "if"}))
)
# A replacement-timing wrapper ("The next time … would …, <effect>", "The first time
# …, <effect>") — consume up to the comma so dispatch lands on the replacing effect
# (often "prevent …" / "it deals …"). phase strips the same wrapper before the effect.
_REPLACEMENT_PREFIX = comb.value(
    None,
    comb.seq3(
        comb.alt(
            comb.tag("the next time"),
            comb.tag("the first time"),
            comb.tag("the second time"),
        ),
        comb.take_until(","),
        comb.tag(","),
    ),
)
_CONNECTIVE_PREFIX = comb.value(
    None,
    comb.alt(
        comb.tag("you may "),
        comb.tag("may "),  # after a player prefix: "target player may draw"
        comb.tag("then "),
        comb.tag("also "),  # "… , also regenerate ~"
        comb.tag("instead "),
        comb.tag("secretly "),  # "… each secretly choose" -> choose
        comb.tag("simultaneously "),
    ),
)
# An activation cost "{…}…: " (activated abilities) — consume the leading "{" symbol
# run up to the cost/effect "': '" so dispatch lands on the effect, not the "{".
_COST_PREFIX = comb.value(
    None, comb.seq3(comb.tag("{"), comb.take_until(": "), comb.tag(": "))
)
# A planeswalker loyalty cost "[+1]: " / "[-3]: " / "[0]: " — consume the bracketed
# cost so dispatch lands on the loyalty ability's effect.
_LOYALTY_PREFIX = comb.value(
    None, comb.seq3(comb.tag("["), comb.take_until("]: "), comb.tag("]: "))
)
# A leading player subject ("Target player reveals …", "Each opponent …") — consume
# it so dispatch sees the verb the player performs. Includes the SELF subject "~"
# (the IR's self-name placeholder: "~ deals 2 damage …") and "it"/"its" (a back-ref
# to the just-named permanent) so the verb that follows dispatches.
_PLAYER_PREFIX = comb.value(
    None,
    comb.alt(
        comb.tag("each player "),
        comb.tag("each opponent "),
        comb.tag("they "),
        comb.tag("players "),
        comb.tag("each of them "),
        comb.tag("you and that player each "),
        comb.tag("you and target player each "),
        comb.tag("you and target opponent each "),
        comb.tag("that source's controller "),
        # CR 725 (end the turn) — Obeka's activated-ability grant reads "The
        # player whose turn it is may end the turn." Peeling this subject
        # lands dispatch on "may end the turn", which the connective prefix
        # then strips to "end the turn" for the verb table.
        comb.tag("the player whose turn it is "),
        comb.tag("target player "),
        comb.tag("target opponent "),
        comb.tag("target creature "),
        comb.tag("target permanent "),
        comb.tag("another target creature "),
        comb.tag("each other creature you control "),
        comb.tag("nontoken creatures you control "),
        comb.tag("creatures you control "),
        comb.tag("creatures your opponents control "),
        comb.tag("up to one other target creature "),
        comb.tag("up to one target creature "),
        comb.tag("up to one "),
        comb.tag("each creature "),
        comb.tag("all creatures "),
        comb.tag("that player "),
        comb.tag("this creature "),
        comb.tag("this permanent "),
        comb.tag("that creature "),
        comb.tag("~'s "),
        comb.tag("~ "),
        comb.tag("its "),
        comb.tag("it "),
    ),
)
# A leading duration / distribution clause ("Until end of turn, …", "This turn, …",
# "For each player, …") — consumed so dispatch lands on the effect verb. phase strips
# the same timing wrapper before parsing the effect.
_DURATION_PREFIX = comb.value(
    None,
    comb.alt(
        comb.tag("until end of turn, "),
        comb.tag("this turn, "),
        comb.tag("during your turn, "),
        comb.tag("once each turn, "),
        comb.tag("once during each of your turns, "),
        comb.value(
            "", comb.seq3(comb.tag("during "), comb.take_until(", "), comb.tag(", "))
        ),
        # coerced to str so `alt`'s members are homogeneous Parser[str].
        comb.value(
            "", comb.seq3(comb.tag("for each "), comb.take_until(", "), comb.tag(", "))
        ),
    ),
)
_PREFIX = comb.preceded(
    comb.ws(),
    comb.alt(
        _CHAPTER_PREFIX,
        _ABILITY_WORD_PREFIX,
        _COST_PREFIX,
        _LOYALTY_PREFIX,
        _REPLACEMENT_PREFIX,
        _TRIGGER_PREFIX,
        _DURATION_PREFIX,
        _PLAYER_PREFIX,
        _CONNECTIVE_PREFIX,
    ),
)

# A compound "<primary instruction>, then <object> phase(s) in/out" clause
# (Equipoise: "choose a land ..., then the chosen permanents phase out";
# Spectral Adversary: "put ... counters ..., then ... phase out"): CR
# 702.26a's phasing idiom, chained via "then" as a SECOND, independent
# instruction, sits entirely outside the reach of the leading verb's own
# arm below — ``choose``'s bare keyword match and ``_PUT``'s
# take_until("counter") both stop consuming once THEIR OWN (real, but
# incomplete) object completes, leaving this "then" tail unconsumed and
# unexamined by the cursor-anchored dispatch. Tried FIRST (before every
# other verb arm) so the chained phasing idiom wins. Requires the
# immediate next word after "phase(s)" be "in"/"out" — the CR 702.26a verb
# idiom itself, same guard as the bare phasing arm below (never a
# phase-of-the-turn reference); gated on the literal word "then" so a
# clause with no compound tail is entirely unaffected.
_THEN_PHASING = comb.value(
    "phasing",
    comb.seq3(
        comb.find_word({"then"}),
        comb.find_word({"phase", "phases"}),
        comb.keyword({"in", "out"}),
    ),
)
# Verb arms that need a look-ahead discriminant (a sub-parse), built from combinators:
# "deal [N] damage" (amount between verb and noun); create-a-copy vs token; return-to-
# battlefield (reanimate) vs to-hand/owner/top (bounce); "add … mana"; "put … counter".
_DEAL_DAMAGE = comb.value(
    "damage", comb.seq2(comb.tag("deal"), comb.take_until("damage"))
)
_CREATE = comb.alt(
    comb.value("clone", comb.seq2(comb.tag("create"), comb.take_until("copy of"))),
    comb.value("make_token", comb.tag("create")),
)
_RETURN = comb.preceded(
    comb.tag("return"),
    comb.alt(
        comb.value("reanimate", comb.take_until("to the battlefield")),
        # graveyard recursion (CR 400.7 / 701.17a): "return ... from ...
        # graveyard ... to ... hand" — a card-in-graveyard source, not a
        # battlefield permanent, so this is distinct from the generic
        # ``bounce`` branches below (a battlefield "return target creature
        # to its owner's hand" never mentions "graveyard" at all). Tried
        # BEFORE the bounce arms so the fuller graveyard-sourced pattern
        # wins when both would otherwise match (a graveyard-return clause
        # always ALSO satisfies "to your/their hand"). Task #np_gyfam: All
        # Suns' Dawn / Rogues' Gallery's "for each color, return ... from
        # your graveyard to your hand" (the "for each " loop wrapper is
        # already peeled by ``_DURATION_PREFIX`` before dispatch reaches
        # here) and Travel Through Caradhras's per-vote "return a card from
        # your graveyard to your hand".
        comb.value(
            "graveyard_return",
            comb.seq2(comb.take_until("graveyard"), comb.take_until("hand")),
        ),
        comb.value("bounce", comb.take_until("to its owner")),
        comb.value("bounce", comb.take_until("to their owner")),
        comb.value("bounce", comb.take_until("to their hand")),
        comb.value("bounce", comb.take_until("to your hand")),
        comb.value("bounce", comb.take_until("to the top")),
    ),
)
_ADD_MANA = comb.alt(
    comb.value("ramp", comb.seq2(comb.tag("add"), comb.take_until("mana"))),
    # "add {C}{C}", "add {R}" — mana symbols, no literal "mana" word.
    comb.value("ramp", comb.seq2(comb.tag("add"), comb.take_until("{"))),
)
# "lose(s) …": a life loss ("loses 4 life") vs an ABILITY/type loss ("loses all
# abilities", "loses flying", "loses all creature types"). take_until("life") picks
# the life sense; otherwise it's an ability_loss (debuff / type-strip).
_LOSE = comb.preceded(
    comb.keyword({"lose", "loses"}),
    comb.alt(
        comb.value("lose_life", comb.take_until("life")),
        comb.value("ability_loss", comb.succeed(None)),
    ),
)
# "put …" branches by what's put where: "put a +1/+1 counter" (place_counter), "put X
# onto the battlefield" (reanimate — recur a card into play from a non-cast zone),
# "put X into … hand" (bounce). Most specific (counter) first; the zone arms read the
# destination phrase the way _RETURN reads return-destinations.
_PUT = comb.preceded(
    comb.tag("put"),
    comb.alt(
        comb.value("place_counter", comb.take_until("counter")),
        comb.value("reanimate", comb.take_until("onto the battlefield")),
        comb.value("bounce", comb.take_until("into its owner")),
        comb.value("bounce", comb.take_until("into their owner")),
        comb.value("bounce", comb.take_until("into your hand")),
    ),
)
# "reveal/exile cards from the top of your library until …" — the reveal-or-
# exile-until-a-condition dig idiom (CR 701.13 Exile + 701.20a Reveal; phase's
# OWN typed ``RevealUntil``/``ExileFromTopUntil`` tags share this exact text
# shape when its OWN parser parks the clause Unimplemented instead — Mass
# Polymorph / Synthetic Destiny / Push Your Luck's plain "reveal … until …",
# Unpredictable Cyclone's replacement-wrapped "instead exile … until …"). The
# "your library" gate keeps an opponent/other-owner dig off this arm (the
# same direction the typed path's ``reveal_until_player`` reads off the
# node's own ``player`` field); "until" keeps a plain single reveal
# (``RevealTop``'s own tag) from ever reaching this arm. Tried BEFORE
# ``_SIMPLE_VERB``'s bare "exile"/"reveal" tokens (below) so the fuller
# pattern wins when both would match.
_DIG_UNTIL = comb.value(
    "dig_until",
    comb.seq3(
        comb.keyword({"exile", "exiles", "reveal", "reveals"}),
        comb.take_until("your library"),
        # One sentence only: phase v0.104.0 parks Matoc, Lavamancer's impulse
        # draw ("exile the top card of your library. You may play it until the
        # end of your next turn"), whose "until" belongs to the next sentence.
        comb.seq2(comb.tag("your library"), comb.take_until("until", within=".;")),
    ),
)

# The N a "blight N" may spell out (CR 701.68a): a digit, X, or a number word
# (the corpus's blights spell none past "two").
_BLIGHT_COUNTS = frozenset({"x", "one", "two", "three", "four", "five"})

# Single-word imperative verbs (word-boundary-safe via `keyword`, so "draw" doesn't
# fire on "drawback"); plural/3rd-person forms included for triggered phrasings.
_SIMPLE_VERB = comb.alt(
    comb.value("draw", comb.keyword({"draw", "draws"})),
    comb.value("conjure", comb.keyword({"conjure", "conjures"})),
    comb.value("choose", comb.keyword({"choose", "chooses"})),
    comb.value("sacrifice", comb.keyword({"sacrifice", "sacrifices"})),
    comb.value("mill", comb.keyword({"mill", "mills"})),
    comb.value("discard", comb.keyword({"discard", "discards"})),
    comb.value("untap", comb.keyword({"untap", "untaps"})),
    comb.value("tap", comb.keyword({"tap", "taps"})),
    comb.value("shuffle", comb.keyword({"shuffle", "shuffles"})),
    comb.value("destroy", comb.keyword({"destroy", "destroys"})),
    comb.value("exile", comb.keyword({"exile", "exiles"})),
    comb.value("proliferate", comb.keyword({"proliferate", "proliferates"})),
    comb.value("goad", comb.keyword({"goad", "goads"})),
    comb.value("scry", comb.keyword({"scry", "scries"})),
    comb.value("surveil", comb.keyword({"surveil", "surveils"})),
    # Seek (the digital supplement's DD3: a random card matching the criteria
    # from your library, into your hand), parked in a residue phase can't
    # type (Discover the Formula's "Seek three nonland cards, then …").
    comb.value("seek", comb.keyword({"seek", "seeks"})),
    # "reveal(s) {their/his or her/its} hand" (CR 402.3's disclosure family) —
    # the IMPERATIVE action idiom (Alhammarret, High Arbiter: "each opponent
    # reveals their hand. You choose the name of a nonland card revealed this
    # way." — a two-sentence blob phase parks whole as ONE Unimplemented
    # node, no other residue at all), distinct from the bare "reveal" verb
    # below (which would wrongly claim an unrelated "reveal the top card of
    # your library" as a hand-reveal). Third-person only ("their"/"his or
    # her"/"its") — "your hand" (self) never matches, same third-person-only
    # gate as the STATIC "hand_revealed" idiom (STATIC_TOKENS) this mirrors
    # for the IMPERATIVE form. Tried BEFORE the bare "reveal" arm so the
    # fuller phrase wins when both would match. Named "reveal_hand" (not a
    # new synonym) so the OLD-IR supplement path — which uses the grammar
    # TOKEN itself as the ``Effect.category`` verbatim (``_recover_by_verb``,
    # no allowlist gate there) — lands on the SAME category its own
    # ``_recover_hand_disruption`` post-pass already produces for the
    # opp-scoped ``reveal`` case (test_supplement_strips_prefixes_before_
    # verb_dispatch), rather than inventing a category neither IR path
    # recognizes.
    comb.value(
        "reveal_hand",
        comb.seq3(
            comb.keyword({"reveal", "reveals"}),
            comb.alt(
                comb.keyword({"their", "its"}), comb.phrase({"his"}, {"or"}, {"her"})
            ),
            comb.keyword({"hand", "hands"}),
        ),
    ),
    # "reveals three cards from their hand and you choose one of them" (Blackmail,
    # Hollow Specter): part of a hand reveal, which phase parks as an
    # ``unparsed_verb_arguments`` residue. One sentence, third person only.
    comb.value(
        "reveal_hand",
        comb.seq2(
            comb.keyword({"reveal", "reveals"}),
            comb.take_until("from their hand", within=".;"),
        ),
    ),
    comb.value("reveal", comb.keyword({"reveal", "reveals"})),
    comb.value("roll_die", comb.keyword({"roll", "rolls"})),  # "roll a d20", dice
    # "you may pay one or more {E}" (Pia Nalaar, Chief Mechanic): an energy
    # payment (CR 107.14), which phase parks as unparsed_verb_arguments.
    comb.value(
        "energy_payment",
        comb.seq2(comb.keyword({"pay"}), comb.take_until("{e}", within=".;")),
    ),
    comb.value("pay_cost", comb.keyword({"pay"})),  # "Pay 3 life", "pay {2}{R}" (cost)
    comb.value("fight", comb.keyword({"fight", "fights"})),  # "fights target creature"
    # Manifest = card face down as a 2/2 (CR 701.40), not a token — own category.
    comb.value("manifest", comb.keyword({"manifest", "manifests"})),
    comb.value("clash", comb.keyword({"clash"})),  # "clash with defending player"
    comb.value("discover", comb.keyword({"discover", "discovers"})),
    # Investigate (CR 701.16a: "Create a Clue token") keeps its own token so the
    # recovered node earns the native Investigate concept the Clue lane reads.
    comb.value("investigate", comb.keyword({"investigate", "investigates"})),
    # Craft (CR 702.166) — exile this + materials, return it transformed: a transform.
    comb.value("transform", comb.keyword({"craft"})),
    comb.value("suspect", comb.keyword({"suspect", "suspects"})),  # CR 701.61
    comb.value("place_counter", comb.keyword({"adapt", "adapts"})),  # CR 701.43
    comb.value("regenerate", comb.keyword({"regenerate", "regenerates"})),  # CR 701.19
    comb.value("convert", comb.keyword({"convert", "converts"})),  # FF convert
    comb.value("station", comb.keyword({"station", "stations"})),  # spacecraft Station
    # Ninjutsu (CR 702.49) — return an unblocked attacker, put this onto the
    # battlefield from hand: a put-into-play cheat. The effect is in the reminder
    # (stripped), so map the keyword name itself.
    comb.value("cheat_play", comb.keyword({"ninjutsu"})),
    # Phasing ACTION idiom (CR 702.26a) — "phase(s) out" / "phase(s) in" as an
    # imperative INSTRUCTION (Dream Fighter's combat trigger, Spectral
    # Adversary's ETB, The Phasing of Zhalfir's Saga chapter), distinct from
    # the printed Phasing KEYWORD (a pure keyword-array field-lookup, no
    # effect node at all — see ``_keyword_field_signals``'s own row). The
    # bare word "phase" is NOT itself the tell — "combat phase" / "main
    # phase" (a NOUN, Fatespinner / Trench Behemoth) would over-fire the
    # ``scan_clause`` positional scan otherwise (corpus-verified); requiring
    # the immediate next word be "in"/"out" is the CR 702.26a verb idiom
    # itself, never a phase-of-the-turn reference.
    comb.value(
        "phasing",
        comb.seq2(comb.keyword({"phase", "phases"}), comb.keyword({"in", "out"})),
    ),
    # Keyword abilities that survived as leading text — a closed CR vocabulary mapped
    # to the mechanic each one IS (generalizes to any card with the keyword).
    # Devour (CR 702.82): sacrifice creatures as it enters, ENTER WITH +1/+1
    # counters. Own category fans to sacrifice_outlets (the fodder) AND
    # plus_one_matters (the payoff) + the dedicated has_devour lane.
    comb.value("devour", comb.keyword({"devour", "devours"})),
    comb.value("vanishing", comb.keyword({"vanishing"})),  # CR 702.62 time counters
    # Soulshift returns a card from GY to HAND (CR 702.46) — graveyard recursion,
    # NOT reanimation (which is GY→battlefield). Mislabeling it "reanimate" wrongly
    # marked Spirit-tribal commanders as reanimators.
    comb.value("graveyard_recursion", comb.keyword({"soulshift"})),  # CR 702.46
    comb.value("cost_reduction", comb.keyword({"multikicker"})),  # CR 702.33
    # Foretell (CR 702.143a) keeps its own token: the recovery row decorates it
    # like ``cast_from_zone`` and the foretell lanes read the token itself.
    comb.value("foretell", comb.keyword({"foretell", "foretells"})),
    comb.value("topdeck_select", comb.keyword({"look", "looks"})),  # "look at top N"
    comb.value("damage_prevention", comb.keyword({"prevent", "prevents"})),
    # The four bending keyword-actions (CR 701.65-67, 702.189) — distinct mechanics,
    # one shared `bending` effect category (the per-element synergy lanes are not
    # IR-sliced, so this only completes the parse).
    comb.value(
        "bending",
        comb.keyword(
            {
                "earthbend",
                "earthbends",
                "firebend",
                "firebends",
                "waterbend",
                "waterbends",
                "airbend",
                "airbends",
            }
        ),
    ),
    # Connive (CR 701.50a) and amass (CR 701.47a) — keyword actions phase types
    # as their own nodes; a residue that names one ("it connives X", "amass Orcs
    # X") recovers to the action itself.
    comb.value("connive", comb.keyword({"connive", "connives"})),
    comb.value("amass", comb.keyword({"amass", "amasses"})),
    # Blight (CR 701.68a: "To 'blight N' means to put N -1/-1 counters on a
    # creature you control"): the verb takes its N, so a "blight counter"
    # (Rottenmouth Viper's "for each blight counter on it") is no blight.
    comb.value(
        "blight",
        comb.seq2(
            comb.keyword({"blight", "blights"}),
            comb.satisfy(lambda w: w.isdigit() or w in _BLIGHT_COUNTS),
        ),
    ),
)
# Multi-word verb phrases (order: most specific first).
_VERB = comb.alt(
    _THEN_PHASING,
    _DEAL_DAMAGE,
    comb.value("gain_life", comb.tag("gain life")),
    comb.value("lose_life", comb.tag("lose life")),
    comb.value("gain_control", comb.tag("exchange control")),
    comb.value("gain_control", comb.tag("gain control")),
    comb.value("win_game", comb.tag("win the game")),
    comb.value("lose_game", comb.tag("lose the game")),
    comb.value("attach", comb.tag("attach")),  # "attach it to …"
    # "exchange its power and the power of …" — switch P/T (CR switchpt).
    comb.value("switch_pt", comb.seq2(comb.tag("exchange"), comb.take_until("power"))),
    # "switch its power and toughness" (CR switchpt).
    comb.value("switch_pt", comb.seq2(comb.tag("switch"), comb.take_until("power"))),
    comb.value("skip_step", comb.keyword({"skip", "skips"})),  # "skips … combat phase"
    comb.value("counter_spell", comb.tag("counter target")),
    comb.value("counter_spell", comb.tag("counter that")),
    comb.value("counter_spell", comb.tag("counter it")),  # "…, counter it unless …"
    comb.value("spell_copy", comb.tag("copy that spell")),
    comb.value("spell_copy", comb.tag("copy target spell")),
    comb.value("tutor", comb.tag("search the graveyard")),  # Delirium search-the-GY
    # "distribute N +1/+1 counters among …" — a counter placement.
    comb.value(
        "place_counter", comb.seq2(comb.tag("distribute"), comb.take_until("counter"))
    ),
    # "search your library/hand/graveyard …", "search target player's library" — a
    # search is a tutor (CR 701.23) regardless of the zone searched.
    comb.value("tutor", comb.tag("search your")),
    comb.value("tutor", comb.tag("search target")),
    comb.value("tutor", comb.tag("search their")),  # "search their library …"
    comb.value("tutor", comb.tag("searches their")),  # "<player> searches their …"
    comb.value("tutor", comb.tag("searches your")),
    comb.value("tutor", comb.tag("search that player's")),
    comb.value("tutor", comb.tag("searches that player's")),
    comb.value("redirect", comb.tag("change the target")),  # changetargets -> redirect
    comb.value("pay_cost", comb.tag("pay any amount")),  # "pay any amount of {R}"
    # ETB-with-counters ("enters with X +1/+1 counters", plural "enter with …") → a
    # counter placement.
    comb.value(
        "place_counter",
        comb.seq2(comb.tag("enters with"), comb.take_until("counter")),
    ),
    comb.value(
        "place_counter",
        comb.seq2(comb.tag("enter with"), comb.take_until("counter")),
    ),
    # "get(s) … {E}" — you get energy (CR 107.14: {E} is one energy counter); the
    # reminder "(energy counters)" is stripped, so the symbol is the tell.
    comb.value(
        "gain_energy",
        comb.seq2(comb.keyword({"get", "gets"}), comb.take_until("{e}", within=".;")),
    ),
    # "get(s) … counter(s)" — a player/permanent gains counters (poison/energy/+1+1);
    # the take_until("counter") gate keeps a bare "get" out.
    comb.value(
        "place_counter",
        comb.seq2(comb.keyword({"get", "gets"}), comb.take_until("counter")),
    ),
    # "attacks each combat if able" — a forced-attack restriction (CR 508 must-attack).
    comb.value("force_attack", comb.tag("attacks each combat")),
    # "play with the top card of your library revealed" — play-from-top engine.
    comb.value("cast_from_zone", comb.tag("play with the top")),
    # "you may play that card / those cards / it (this turn)" — impulse/exile play.
    comb.value("cast_from_zone", comb.tag("play that card")),
    comb.value("cast_from_zone", comb.tag("play those cards")),
    comb.value("cast_from_zone", comb.tag("play cards exiled")),
    comb.value("gain_control", comb.tag("you control target")),  # mind-control
    comb.value("gain_control", comb.tag("you control enchanted")),  # Control Magic aura
    comb.value("attach", comb.tag("aura swap")),  # CR 702.65 — swap an Aura in/out
    # an Aura's "Enchant <X>" — defines what it attaches to (voltron/attach lane).
    comb.value("attach", comb.tag("enchant ")),
    # "Move one or more counters from … onto …" (CR movecounters) -> counter_move.
    comb.value("counter_move", comb.seq2(comb.tag("move"), comb.take_until("counter"))),
    # "<player> does the same" — the ellipsis REPEAT-for-another-player
    # construct (CR 608.2h): the clause repeats a WHOLE preceding action for
    # a named player instead of restating it (The Wedding of River Song's
    # "Draw two cards, then you may exile a nonland card … Then target
    # opponent does the same."). The subject itself is already peeled by
    # the EXISTING ``_PLAYER_PREFIX`` table above (its "target opponent " /
    # "target player " / "that player " / "you " members), so dispatch
    # lands here on the bare tail; self-contained tag match, no take_until
    # needed. The lane gates on the SAME-unit self-tagged Draw sibling
    # (:func:`_unit_has_originalcontroller_draw`'s "you and X each draw"
    # precedent) rather than trusting the token blind, so a future card
    # whose repeated action ISN'T a draw stays correctly unserved. Corpus-
    # verified sole hit (1/32,521 commander-legal, full-bulk scan
    # 2026-07-12): no other residue text matches "does the same" at all.
    comb.value("ellipsis_repeat", comb.tag("does the same")),
    # "count the number of X counters (on …)" — a counter TALLY clause (CR
    # 122.1/701.6a "count"): Rumbling Ruin's ETB "count the number of +1/+1
    # counters on creatures you control" whose result feeds a later
    # sentence's threshold. Generic across counter kind (the P1P1-specific
    # gate lives at the lane, mirroring the "draw"/"discard"/"damage"
    # recovered-node raw-read precedent) — the take_until("counter") gate
    # keeps a bare "count" with no counter reference out.
    comb.value(
        "count_operand",
        comb.seq2(comb.keyword({"count", "counts"}), comb.take_until("counter")),
    ),
    # extra land drops ("play an additional land", "play two additional lands") — its
    # own category; the count word between "play" and "additional land" is consumed.
    comb.value(
        "extra_land",
        comb.seq2(comb.tag("play"), comb.take_until("additional land")),
    ),
    # "play lands/cards from the top of your library" etc. — playing from a non-hand
    # zone (the "from" gate keeps "play an additional land" out). cast_from_zone.
    comb.value("cast_from_zone", comb.seq2(comb.tag("play"), comb.take_until("from"))),
    # "cast … from the top/graveyard/exile" — casting from a non-hand zone (the "from"
    # gate keeps "cast a copy" out). cast_from_zone.
    comb.value("cast_from_zone", comb.seq2(comb.tag("cast"), comb.take_until("from"))),
    # "remove a/the … counter (from …)" — a counter removal, the native
    # ``RemoveCounter``'s own token (never a placement); the take_until("counter")
    # gate keeps "remove from combat" out.
    comb.value(
        "remove_counter", comb.seq2(comb.tag("remove"), comb.take_until("counter"))
    ),
    # "flip it" / "flip ~" — turn the permanent over (flip card / face-down): transform.
    comb.value("transform", comb.tag("flip it")),
    comb.value("transform", comb.tag("flip ~")),
    # "turn target … face down/up" — morph/cloak/manifest flip: transform.
    comb.value("transform", comb.seq2(comb.tag("turn"), comb.take_until("face"))),
    # "enters prepared" (CR keyword) — its own category like becomeprepared->prepared.
    comb.value("prepared", comb.tag("enters prepared")),
    # "enters tapped" / "enters the battlefield tapped" — an ETB-tapped state (a real
    # mechanic; not IR-sliced, so this only completes the parse).
    comb.value("enters_tapped", comb.tag("enters tapped")),
    comb.value("enters_tapped", comb.tag("enter tapped")),
    comb.value("enters_tapped", comb.tag("enters the battlefield tapped")),
    # "end the turn" (CR 725) — the expedite-the-turn ACTION (Obeka's grant,
    # after the player-subject + "may " prefixes peel). "until end of turn, "
    # / "at the end of the turn" are a DURATION prefix (different text, a
    # trailing comma, peeled long before dispatch reaches the verb table) so
    # neither shadows nor is shadowed by this arm.
    comb.value("end_the_turn", comb.tag("end the turn")),
    _ADD_MANA,
    _PUT,
    _CREATE,
    _RETURN,
    _LOSE,
    _DIG_UNTIL,
    _SIMPLE_VERB,
)
# An effect clause: zero or more leading prefixes, whitespace, then the verb.
_EFFECT_CLAUSE = comb.preceded(
    comb.opt(comb.many(_PREFIX)), comb.preceded(comb.ws(), _VERB)
)


def parse_clause(text: str) -> str | None:
    """Parse a clause's imperative effect with the combinator grammar (after
    stripping phase's diagnostic prefix). Returns the matched category, or
    None when the clause has no recognizable imperative."""
    r = _EFFECT_CLAUSE.parse(_FAILED_PREFIX.sub("", text).strip())
    return r[0] if r is not None else None


# The anchored grammar matches the verb at the cursor (after prefixes); but a clause
# whose SUBJECT is a noun phrase we don't peel ("Up to two target creatures you control
# each deal damage", "searches their library …") hides the primary verb a few words in.
# This LAST-RESORT scan advances word-by-word and takes the FIRST known verb — the
# clause's primary action. A cheap keyword guard skips the positional scan unless a
# candidate verb token is even present, so it runs only on the genuine tail.
_PREFIX_PEEL = comb.opt(comb.many(_PREFIX))
_VERB_PRESENT = re.compile(
    r"\b(?:draws?|creates?|destroys?|exiles?|gains?|deals?|mills?|sacrifices?"
    r"|discards?|taps?|untaps?|puts?|searches?|counter|scry|scries|surveils?"
    r"|shuffles?|loses?|reveals?|proliferates?|returns?|conjures?|chooses?"
    r"|goads?|rolls?|prevents?|enters?|enter|moves?|plays?|casts?|removes?"
    r"|fights?|switch|switches|adds?|foretells?|adapts?|crews?|stations?|soulshift"
    r"|regenerates?|converts?|ends?|phases?|connives?|amass(?:es)?|investigates?|blights?"
    r"|seeks?)\b",
    re.IGNORECASE,
)


def scan_clause(text: str) -> str | None:
    """Last-resort word-by-word scan for the clause's primary verb, for a
    clause whose subject hides the verb a few words in. Returns the matched
    category, or None when no known verb is present.

    The scan window is capped at 23 words (was 22) — corpus-measured
    (``category == "other"`` raws where ``parse_clause`` finds nothing at
    the anchor, i.e. the population this scan actually serves, over the
    full committed sidecar via the grammar_digest_dump differential): the
    genuinely-recoverable first-verb tail this scan should widen for
    (Equipoise's own clause included) turned out to be reachable via
    ``_THEN_PHASING`` at the ``parse_clause`` anchor instead, needing no
    cap change at all — a wider cap's ONLY verified-safe gain past 22 is
    two words (23), and even that gain lands solely on non-commander-legal
    Un-set jokes (Nerf War, sAnS mERcY). Word 24 is where a PRE-EXISTING,
    unrelated defect (the bare ``keyword({"look"})`` -> ``topdeck_select``
    arm — over-broad for ANY "look" occurrence, not just "look at the top
    N") starts mis-firing on real commander-legal cards (Focused
    Funambulist's "...does this look balanced?..." has nothing to do with
    a library peek); fixing THAT arm to require "top" nearby flips well
    over a hundred (raw, category) pairs corpus-wide (most cards using
    "look at target ... hand", themselves currently mis-typed
    ``topdeck_select`` by the SAME pre-existing bug) — real, but a
    separate defect with its own blast radius, out of scope for this
    grammar-core pass. 23 is the corpus-verified safe boundary; a wider
    cap is a follow-up, not a "raise it more" tweak of this fix.
    """
    s = _FAILED_PREFIX.sub("", text).strip()
    peeled = _PREFIX_PEEL.parse(s)
    body = peeled[1].strip() if peeled is not None else s
    if not _VERB_PRESENT.search(body):
        return None
    words = body.split()
    for i in range(1, min(len(words), 23)):
        r = _VERB.parse(" ".join(words[i:]))
        if r is not None:
            return r[0]
    return None


# ── static-line grammar (the STATIC-clause analog of parse_clause) ────────────
# A static names the AFFECTED set BEFORE its verb (an anthem, a restriction, an
# ability grant), so — unlike the imperative verb grammar above, which is a
# cursor-anchored parse — static-line recovery is a DISCRIMINANT: does the
# clause (after stripping phase's diagnostic prefix) contain a recognized
# static idiom ANYWHERE. ``STATIC_TOKENS`` is an ordered table of (compiled
# pattern, token) rows, first match wins; ``static_token`` is its pure lookup
# fn, the static-line sibling of ``parse_clause``/``scan_clause``. Today wired
# crosswalk-side only (:mod:`recovery`'s ``_recover`` tries it as the third
# fallback); the supplement's ``_recover_static_pattern`` arms migrate INTO
# this shared table per-key later, same strangler discipline as the effect-
# verb grammar (no legacy behavior change from adding a row here alone).
STATIC_TOKENS: tuple[tuple[re.Pattern[str], str], ...] = (
    # evasion-denial idiom (CR 509.1b/702.14): "can be blocked as though
    # it/they didn't have [landwalk/those abilities]" — an anti-evasion
    # static (Staff of the Ages) whose grant phase leaves an Unimplemented
    # parse-failure residue the typed IgnoreLandwalkForBlocking static read
    # never reaches. "can't be blocked" (an evasion GRANT) never matches —
    # the idiom is "CAN be blocked as though".
    (
        re.compile(
            r"\bcan be blocked as though (?:it|they) did(?:n'?t| not) have\b",
            re.IGNORECASE,
        ),
        "evasion_denial",
    ),
    # coin-flip idiom (CR 705.1/705.3): "flip a coin", "flip one or more
    # coins", "those coins come up heads" (a flip-FIXING static — Edgar,
    # King of Figaro's "Two-Headed Coin", Molten Sentry's modal ETB flip).
    # Both land in an Unimplemented node the imperative verb grammar's
    # SIMPLE_VERB table has no "flip" arm for (a flip-fixing static never
    # itself instructs a plain flip the way "draw"/"destroy" do — CR
    # 705.3 lets the static OVERRIDE the actual coin-flip result). Mirrors
    # the OLD-IR ``_COIN`` static-pattern regex byte-for-byte (verbatim
    # extraction discipline, ADR-0038) so the two paths draw the same line.
    (
        re.compile(r"\bflips?\b[^.]{0,18}\bcoins?\b", re.IGNORECASE),
        "coin_flip",
    ),
    # opponent cast-lock idiom (CR 601.3/604.1): "each opponent can't cast
    # ..." (Lavinia, Azorius Renegade) -- a dynamic-threshold restriction
    # ("... with mana value greater than the number of lands that player
    # controls") phase's own static parser can't build, leaving an
    # Unimplemented parse-failure residue the typed AddRestriction read
    # never reaches. Mirrors the OLD-IR supplement._CANT + third-party
    # scope-repair idiom for this exact "opponent can't cast" phrasing.
    (
        re.compile(r"\bopponents? can'?t cast\b", re.IGNORECASE),
        "stax_cast_lock",
    ),
    # opponent spell-tax idiom (CR 601.2f: a cost increase is part of the total
    # cost): "A spell cast by an opponent this way costs {2} more to cast" (Soul
    # Partition — phase v0.133.0 types the exile and the play permission and
    # parks this sentence as ``unrecognized_clause_head``). Only a surcharge on
    # an opponent's spells: "This spell costs {1} more" (a self-tax) and an owner's
    # "costs more" name no opponent. Corpus (phase v0.133.0, every parked clause
    # with "costs … more"): Soul Partition, Elspeth Conquers Death, Hinata,
    # Dawn-Crowned, Stalwart Realmwarden, Tax Collector; all but Soul Partition
    # already read stax_taxes by another arm.
    (
        re.compile(
            r"\bspells?\b[^.]*\b(?:by (?:an|target|your) opponents?|"
            r"opponents? casts?)\b[^.]*\bcosts? (?:\{[^}]+\})+ more\b",
            re.IGNORECASE,
        ),
        "opponent_spell_tax",
    ),
    # hand-revealed idiom (CR 402.3's disclosure family): "plays with
    # {their/its} hand revealed" (Sen Triplets' "can't cast spells ... and
    # plays with their hand revealed" restriction fragment, Stromgald
    # Spy's granted "have defending player play with their hand
    # revealed") — a THIRD-PERSON continuous reveal phase's own static
    # parser leaves Unimplemented (Sen Triplets: split across TWO
    # Unimplemented fragments by its own "This turn, that player can't
    # cast ... OR activate abilities" disjunction). "your hand revealed"
    # (self) never matches — third-person only.
    (
        re.compile(
            r"\bplays? with (?:their|its|his or her) hand revealed\b",
            re.IGNORECASE,
        ),
        "hand_revealed",
    ),
    # A P/T shrink its parsers failed on (CR 613.4c, layer 7c): "Enchanted
    # creature gets -X/-X, where X is the number of creature cards in its
    # controller's graveyard" (Death's Approach), "-X/-0" (Disturbing
    # Conversion), Nuclear Fallout's "get twice -X/-X", Sewer Plague's
    # "perpetually gets -2/-2". Both stats signed down ("-0/-N" counts), never a
    # "+N/-N" trade-off. Corpus precision (commander-legal, phase v0.104.0):
    # exactly those first three; off-format it also reads Sewer Plague, Alora,
    # Craving of Yeenoghu and Undersimplify's perpetual shrinks.
    (
        re.compile(r"\bgets?(?: twice)? -(?:\d+|X)/-(?:\d+|X)\b", re.IGNORECASE),
        "debuff",
    ),
)


def static_token(text: str) -> str | None:
    """Match a STATIC clause (after stripping phase's diagnostic prefix)
    against :data:`STATIC_TOKENS`, first row wins. Returns the matched
    token, or None when no known static idiom is present."""
    s = _FAILED_PREFIX.sub("", text).strip()
    for pattern, token in STATIC_TOKENS:
        if pattern.search(s):
            return token
    return None


# ── Replacement idioms: the redirect, the counter bonus, the exile instead ──────
# Replacement idioms whose effect IS the replacement (CR 614.1a), so the verb
# inside them ("put … counters", "dealt to") names the replaced event, not an
# instruction the imperative grammar should read. Each is anchored to its own
# sentence: a clause that OPENS on one reads as the idiom (Prairie Dog's "if you
# would put one or more +1/+1 counters on a creature you control, put that many
# plus one … instead" — otherwise a ``place_counter`` the seam refuses as a
# replacement); one met in a later sentence is a later instruction of the clause
# (``recovery._later_clauses``), and the verb grammar reads the clause without it.
# Phase v0.104.0 parks each as an ``Unimplemented`` residue; a phase fix types the
# replacement and the token's fire count drops to 0 (``bump-phase-pin`` flags it).
#
# Corpus precision (commander-legal, phase v0.104.0): ``damage_redirect`` re-
# decorates 21 nodes on 19 cards, every one a CR 614.9 redirection (Kjeldoran
# Royal Guard, Shimian Night Stalker, Oracle's Attendants, Karona's Zealot, Ascent
# of the Worthy twice, Kor Chant, Kor Dirge, Sivvi's Valor, Turn the Tables, Blood of
# the Martyr, Personal Incarnation, Captain's Maneuver, Ward of Piety, Hazduhr the
# Abbot, Glarecaster, Mirrorwood Treefolk, Treacherous Link, Megatron);
# ``counter_bonus`` exactly 2 (Prairie Dog, Zabaz, the Glimmerwasp).
REPLACEMENT_TOKENS: tuple[tuple[re.Pattern[str], str], ...] = (
    # A redirection effect (CR 614.9: damage that would be dealt to one battle,
    # creature, planeswalker or player is dealt to another instead): "All combat
    # damage that would be dealt to you … is dealt to ~ instead" (Kjeldoran Royal
    # Guard), "… is dealt to another target creature" (Kor Chant, cut before its
    # "instead"), "you may have that damage dealt to you" (Blood of the Martyr).
    (
        re.compile(
            r"\bdamage\b[^.]*?\bwould be dealt\b[^.]*\bdealt to\b", re.IGNORECASE
        ),
        "damage_redirect",
    ),
    # A counter-placement bonus (CR 122.1, 614.1a): "if you would put one or more
    # +1/+1 counters on a creature you control, put that many plus one … instead"
    # (Prairie Dog), "If a modular triggered ability would put one or more +1/+1
    # counters on a creature you control, that many plus one … instead" (Zabaz).
    # Counters on a permanent only: a player's counters ("If you would get one or
    # more counters" — Winding Constrictor's second sentence, Izzet
    # Generatorium's {E}) are another mechanic.
    (
        re.compile(
            r"\bput one or more\b[^.]*\bcounters? on\b[^.]*\bthat many plus\b",
            re.IGNORECASE,
        ),
        "counter_bonus",
    ),
    # A spell exiled instead of going to a graveyard (CR 614.1a): "you may exile
    # that spell instead of putting it into its owner's graveyard as it resolves"
    # (Forger's Foundry's mana rider). The graveyard is the destination the
    # replacement takes the card away from, so ``crosswalk.diverts_from_graveyard``
    # reads the token and the graveyard lane's text mirror leaves the clause alone.
    # Corpus precision (all of card-data, phase v0.118.0): exactly 1 residue,
    # Forger's Foundry; phase types the other forms (``Counter`` + ``ChangeZone``,
    # ``ExileResolvingSpellInsteadOfGraveyard``).
    (
        re.compile(
            r"\bexiles?\b[^.]*\binstead of (?:putting|being put)\b[^.]*\bgraveyard\b",
            re.IGNORECASE,
        ),
        "exile_instead",
    ),
)

# A sentence of a clause: up to and including its period (or the clause's end).
_SENTENCE_RX = re.compile(r"[^.]+(?:\.|$)")


def replacement_sentences(text: str) -> list[tuple[int, int, str]]:
    """``(start, end, token)`` of each sentence of ``text`` a
    :data:`REPLACEMENT_TOKENS` row matches, first row winning per sentence."""
    out: list[tuple[int, int, str]] = []
    for m in _SENTENCE_RX.finditer(text):
        for pattern, token in REPLACEMENT_TOKENS:
            if pattern.search(m.group(0)):
                out.append((m.start(), m.end(), token))
                break
    return out


def replacement_token(text: str) -> str | None:
    """The replacement idiom ``text`` OPENS on — its first sentence, phase's
    diagnostic prefix included ("Replacement pattern matched but line failed
    replacement parser: All damage …") — or ``None``."""
    spans = replacement_sentences(text)
    if spans and not text[: spans[0][0]].strip():
        return spans[0][2]
    return None


# ── Energy payments parked as statics ──────────────────────────────────────────
# An energy payment a residue states (CR 107.14: "To pay {E}, a player removes one
# energy counter from themselves"): a keyword cost paid in {E} ("Replicate—Pay
# {E}{E}{E}" — Reiterating Bolt; "Unearth—Pay eight {E}" — Salvation Colossus;
# "Reconfigure—Pay {2} or {E}{E}{E}" — Razorfield Ripper) or an activation gated
# on {E} paid ("Activate only if you've paid or lost four or more {E}" — Izzet
# Generatorium). No verb the imperative grammar reads opens these, so the
# last-resort static table carries the idiom.
STATIC_TOKENS = (
    *STATIC_TOKENS,
    (re.compile(r"\b(?:pay|paid)\b[^.]*?\{E\}", re.IGNORECASE), "energy_payment"),
)


# ── A self-discount phase parks ────────────────────────────────────────────────
# "This spell costs {1} less to cast if you control a Spirit. It also costs {1}
# less to cast if you control an enchantment." (Geistlight Snare): phase parks the
# second sentence as its own residue, "It also costs {1} less to cast", whose "it"
# is the spell. A whole discount its static parser fails on parks the same way
# ("This spell costs {3} less to cast for each other spell cast this turn" —
# Thrasta, Tempest's Roar; Korvold, Gleeful Glutton; The Balrog, Durin's Bane).
STATIC_TOKENS = (
    *STATIC_TOKENS,
    (
        re.compile(
            r"^(?:it also|this spell) costs\b[^.]*\bless(?: to cast)?\b", re.IGNORECASE
        ),
        "self_discount",
    ),
)


# ── A class cost reduction phase parks ─────────────────────────────────────────
# "Spells you cast from your graveyard this turn cost {2} less to cast" (Shellfish
# Scholar), "spells you cast from exile this turn cost {X} less to cast, where X
# is …" (Commander Liara Portyr): a cost reduction for a class of spells (CR
# 601.2f), never a permission to cast from that zone — the "cast … from" the verb
# scan would read is the class's own description.
_CLASS_COST_REDUCTION_RX = re.compile(
    r"^[^.]*?\bspells? you cast\b[^.]*?\bcosts? (?:\{[^}]*\})+ less\b", re.IGNORECASE
)


def class_cost_reduction(text: str) -> bool:
    """Whether a parked clause is a cost reduction for a class of spells you
    cast ("Spells you cast from your graveyard this turn cost {2} less to cast"
    — Shellfish Scholar): :data:`_CLASS_COST_REDUCTION_RX`."""
    return bool(_CLASS_COST_REDUCTION_RX.search(_FAILED_PREFIX.sub("", text).strip()))


# ── Keyword grants: the keywords a clause puts on a body ───────────────────────
# Where phase drops a keyword from a node it otherwise types — a static def whose
# ``modifications`` leave out a "has flying" its own description states, a residue
# parking "create X 1/1 black Faerie Rogue creature tokens with flying" or "it gains
# flying until end of turn" — the keyword survives only in that node's clause.
# :func:`keyword_grants` reads it there, word by word over the node's own text
# (never the card's whole oracle): ``dropped_keywords`` restores a static def's
# grant before strict load, and the recovery stage records a residue's
# (``ConceptNode.body_keywords``).
#
# The keyword abilities a clause may hand a body (CR 702), by their words: the
# keyword counters' kinds (CR 122.1b) less decayed and exalted, which no dropped
# grant of the corpus names, plus the other keywords a keyword tribe pages that
# one does (banding — Wall of Caltrops; defender — Guardian Zendikon; prowess —
# Swiftspear's Teachings' boon; ward — Better Offer; battle cry — Marshland
# Hordemaster's parked "~ perpetually gains battle cry", a boost of your other
# attackers, CR 702.91a).
GRANT_KEYWORDS: tuple[str, ...] = (
    "flying",
    "first strike",
    "double strike",
    "deathtouch",
    "haste",
    "hexproof",
    "indestructible",
    "lifelink",
    "menace",
    "reach",
    "trample",
    "vigilance",
    "banding",
    "defender",
    "prowess",
    # battle cry in phase's spelling (``Battlecry``), read by its words through
    # :data:`_KEYWORD_ALIASES`
    "battlecry",
    "shadow",
    "ward",
    # Umbra armor (CR 702.89a), in phase's spelling: its ``TotemArmor``, the
    # keyword's old name, which :data:`_KEYWORD_ALIASES` reads it by too.
    "totem armor",
)
#: A keyword's other name, read as its :data:`GRANT_KEYWORDS` spelling.
_KEYWORD_ALIASES: dict[str, str] = {
    "umbra armor": "totem armor",
    "battle cry": "battlecry",
}


def ward_generic_cost(text: str) -> int | None:
    """The generic mana a clause's "ward {N}" costs (CR 702.21a: "Ward [cost]"),
    or ``None`` for another cost ("ward—Pay 2 life") or none."""
    words = text.split()
    for word, after in itertools.pairwise(words):
        cost = after.rstrip(".,;)")
        if (
            comb.norm_word(word) == "ward"
            and cost.startswith("{")
            and cost.endswith("}")
            and cost[1:-1].isdigit()
        ):
            return int(cost[1:-1])
    return None


_KEYWORD_ITEM = comb.alt(
    *(
        comb.value(kw, comb.phrase(*({w} for w in name.split())))
        for name, kw in (
            *((kw, kw) for kw in GRANT_KEYWORDS),
            *_KEYWORD_ALIASES.items(),
        )
    )
)


_WORD = comb.word()
# The words a keyword grant can't be read without (``keyword_grants``' cheap
# exit): each vocabulary keyword's last word.
_KEYWORD_WORDS = frozenset(
    kw.split()[-1] for kw in (*GRANT_KEYWORDS, *_KEYWORD_ALIASES)
)


def _keyword_item(*, counter: bool) -> comb.Parser[str]:
    """One keyword of a list; with ``counter``, only one naming a counter's kind
    ("a flying counter", CR 122.1b), else only one naming the keyword itself —
    never "hexproof from blue": that is a hexproof ability (CR 702.11d), but a
    restored ``AddKeyword(Hexproof)`` would drop its quality, and phase types it
    (``HexproofFrom``) wherever the corpus grants it."""

    def go(s: str) -> tuple[str, str] | None:
        r = _KEYWORD_ITEM.run(s)
        if r is None:
            return None
        nxt = _WORD.run(r[1])
        after = comb.norm_word(nxt[0]) if nxt is not None else ""
        if after == "from" or (after in ("counter", "counters")) is not counter:
            return None
        return r

    return comb.Parser(go)


_KEYWORD = _keyword_item(counter=False)
_KEYWORD_COUNTER = _keyword_item(counter=True)


def _other_ability_item(s: str) -> tuple[str, str] | None:
    """An item of a keyword list outside the vocabulary — one word followed by a
    comma or by the list's "and" / "or" ("banding, first strike, or trample",
    "prowess or haste") — read as ``""``."""
    w = _WORD.run(s)
    if w is None or not w[0].rstrip(",").isalpha():
        return None
    nxt = _WORD.run(w[1])
    if w[0].endswith(",") or (
        nxt is not None and comb.norm_word(nxt[0]) in ("and", "or")
    ):
        return ("", w[1])
    return None


# A "protection from <quality>" item of a keyword list ("double strike,
# protection from red, vigilance, or shadow" — Jodah's Avenger), read as "": a
# protection ability (CR 702.16a) the vocabulary leaves out.
_PROTECTION_ITEM = comb.value(
    "", comb.preceded(comb.phrase({"protection"}, {"from"}), _WORD)
)
_LIST_ITEMS = comb.many(
    comb.preceded(
        comb.opt(comb.keyword({"and", "or"})),
        comb.alt(
            _KEYWORD,
            _PROTECTION_ITEM,
            comb.Parser(_other_ability_item),
        ),
    )
)


def _keyword_list(s: str) -> tuple[list[str], str] | None:
    """A keyword list naming at least one vocabulary keyword: "flying,
    vigilance, deathtouch, or haste" (the word reader strips the commas), "banding,
    first strike, or trample" (one ability outside the vocabulary)."""
    items, rest = _LIST_ITEMS.run(s) or ([], s)  # many never fails
    kws = [k for k in items if k]
    return (kws, rest) if kws else None


_KEYWORD_LIST = comb.Parser(_keyword_list)
# "has flying", "gain trample", "gains your choice of flying, vigilance, …".
_GRANT = comb.preceded(
    comb.seq2(
        comb.keyword({"has", "have", "gains", "gain"}),
        comb.opt(comb.phrase({"your"}, {"choice"}, {"of"})),
    ),
    _KEYWORD_LIST,
)
# A keyword chosen for a body: "choose flying or indestructible at random.
# Blitzwing gains that ability" (each option read, as ``reads.keyword_bodies``
# reads a typed keyword choice — Gabriel Angelfire).
_CHOOSE = comb.preceded(comb.keyword({"choose"}), _KEYWORD_LIST)
# A later keyword of a grant whose items each carry their own condition: "has
# trample as long as you control a Beast, haste as long as you control a Goblin, …"
# (Tribal Golem), "gain trample if you control a Dwarf and hexproof if you control
# an Elf" (Doors of Durin).
_GRANT_CONTINUED = comb.seq3(
    comb.opt(comb.keyword({"and"})), _KEYWORD, comb.keyword({"as", "if"})
).map(lambda r: [r[1]])
# "The same is true for first strike, double strike, …, and vigilance": a list that
# may name abilities outside the vocabulary ("protection", "landwalk").
_SAME_IS_TRUE = comb.preceded(
    comb.phrase({"the"}, {"same"}, {"is"}, {"true"}, {"for"}),
    comb.take_until_clause(delims="."),
)
# "is a 4/4 Elemental creature with reach and haste" (an animation's keywords).
_CREATURE_WITH = comb.preceded(
    comb.seq2(comb.keyword({"creature", "creatures"}), comb.keyword({"with"})),
    _KEYWORD_LIST,
)
# "create X 1/1 black Faerie Rogue creature tokens with flying".
_TOKEN_WITH = comb.preceded(
    comb.seq2(comb.keyword({"token", "tokens"}), comb.keyword({"with"})),
    _KEYWORD_LIST,
)
# A token's characteristics line, from its power/toughness on: "1/2 blue Moonfolk
# with flying" (a mode of Genku, Future Shaper's "create a creature token with
# those characteristics").
_CHARACTERISTICS_WITH = comb.bounded_scan(
    comb.preceded(comb.keyword({"with"}), _KEYWORD_LIST), delims='.;"•'
)
# "put a +1/+1 counter and a lifelink counter on that creature", "enters with an
# additional +1/+1 counter, trample counter, and vigilance counter on it".
_COUNTERS = comb.seq2(
    _KEYWORD_COUNTER,
    comb.many(
        comb.preceded(
            comb.seq2(
                comb.opt(comb.keyword({"and", "or"})), comb.opt(comb.keyword({"a"}))
            ),
            _KEYWORD_COUNTER,
        )
    ),
).map(lambda r: [r[0], *r[1]])

# A word of the clause before a grant that makes it no grant: a negation ("doesn't
# have flying", "can't have or gain flying", "remove a flying counter") or a
# condition ("if it has flying", "as long as enchanted creature has vigilance").
_NEGATING = frozenset(
    {"doesnt", "dont", "cant", "cannot", "not", "no", "never", "isnt"}
    | {"remove", "removes"}
)
_CONDITIONAL = frozenset({"if", "as", "unless", "while", "when", "whenever"})
# The word right before the verb when it's a filter's: "creatures that have
# flying", "a creature card with flying".
_FILTERING = frozenset({"that", "which", "who", "with"})
# What ends the clause a grant's preceding words are read over.
_CLAUSE_BREAKS = ",.;:—•"
# A word of the sentence before a keyword counter that places it ("put a flying
# counter on it", "enters with an additional … trample counter").
_PLACING = frozenset({"put", "puts", "enters", "enter"})
# A word of the clause before "creature with …" that makes it the object's own
# characteristics ("becomes a 3/3 Illusion creature with flying", "enters as a 5/2
# creature with haste", "it's a 1/1 Spirit creature with flying"); never "X is the
# number of attacking creatures with flying".
_BECOMING = frozenset({"become", "becomes", "enters", "its"})


def _pt_word(w: str) -> bool:
    """Whether a normalized word is a power/toughness ("1/2", "x/x")."""
    parts = w.split("/")
    return len(parts) == 2 and all(p.isdigit() or p in ("x", "*") for p in parts)


def _unquoted(text: str) -> str:
    """``text`` without its quoted spans: a granted ability's own words ('has
    "{1}: ~ gains flying until end of turn"' grants that ability, not flying)."""
    return " ".join(text.replace("“", '"').replace("”", '"').split('"')[::2])


def _keywords_in(span: str) -> list[str]:
    """Every vocabulary keyword a list span names, past the words it doesn't
    know ("protection", "landwalk")."""
    out: list[str] = []
    rest = span
    while rest.strip():
        r = _KEYWORD.run(rest)
        if r is not None:
            out.append(r[0])
            rest = r[1]
            continue
        w = _WORD.run(rest)
        if w is None:
            break
        rest = w[1]
    return out


def leading_keywords(text: str) -> frozenset[str]:
    """The vocabulary keywords ``text`` opens on as a list: a counter kind phase
    read as the rest of its clause ("flying and with x +1/+1" — Dralnu's Pet's "it
    enters with flying and with X +1/+1 counters"; "trample. the token enters with
    x +1/+1" — Printlifter Ooze's token)."""
    r = _KEYWORD_LIST.run(text)
    return frozenset(r[0]) if r is not None else frozenset()


_GATING = _NEGATING | _CONDITIONAL
# The verbs a grant opens on ("has flying", "gain trample").
_GRANT_VERBS = frozenset({"has", "have", "gains", "gain"})


def keyword_grants(
    text: str,
    *,
    quoted: bool = False,
    creature_with: Literal["any", "stated"] | None = None,
    tokens: bool = False,
    counters: bool = False,
    grants: bool = True,
) -> frozenset[str]:
    """The keywords (``reads.keyword_subject`` spelling) ``text`` — one node's own
    clause — grants: a "has" / "gain(s)" keyword list or a "choose" one that no
    earlier word of its clause negates, conditions or makes a filter's, the
    list's conditioned continuations, and a "The same is true for …" list.
    ``quoted`` keeps a quoted ability's words; ``creature_with`` reads an
    animation's "creature with …" too — ``"any"`` where the caller knows the node
    animates, ``"stated"`` only where its clause says so ("becomes a 3/3 …
    creature with haste", never "except by creatures with flying"); ``tokens``
    reads a token's "token(s) with …" and a characteristics line ("1/2 blue
    Moonfolk with flying"), ``counters`` the keyword counters a clause places
    ("put a flying counter on it"). Without ``grants`` only the bodies the clause
    makes are read (an animation's, a token's), never a grant onto a body already
    there."""
    rest = _FAILED_PREFIX.sub("", text if quoted else _unquoted(text))
    if not _KEYWORD_WORDS & {comb.norm_word(w) for w in rest.split()}:
        return frozenset()
    out: set[str] = set()
    last = ""  # the clause's previous word
    gated = becoming = False  # a gating / becoming word earlier in the clause
    granted = placing = False  # a grant / a placing word earlier in the sentence
    head = True  # at the clause's first word
    while rest.strip():
        w = _WORD.run(rest)
        if w is None:
            break
        word = comb.norm_word(w[0])
        r = None
        if grants and word in _GRANT_VERBS and not gated and last not in _FILTERING:
            r = _GRANT.run(rest)
        elif grants and word == "choose" and not gated:
            r = _CHOOSE.run(rest)
        elif grants and word == "the":
            same = _SAME_IS_TRUE.run(rest)
            if same is not None:
                r = (_keywords_in(same[0]), same[1])
        elif word in ("creature", "creatures") and (
            creature_with == "any" or (creature_with == "stated" and becoming)
        ):
            r = _CREATURE_WITH.run(rest)
        elif word in ("token", "tokens") and tokens:
            r = _TOKEN_WITH.run(rest)
        elif head and tokens and _pt_word(word):
            r = _CHARACTERISTICS_WITH.run(w[1])
        if r is None and grants and granted and last not in _FILTERING:
            r = _GRANT_CONTINUED.run(rest)
        if r is None and counters and placing and not gated:
            r = _COUNTERS.run(rest)
        if r is not None:
            out.update(r[0])
            granted, head, rest = True, False, r[1]
            continue
        head = False
        placing = placing or word in _PLACING
        if any(ch in _CLAUSE_BREAKS for ch in w[0]):
            last, gated, becoming = "", False, False
            head = w[0].strip() == "•"
            if "." in w[0]:
                granted = placing = False
        else:
            last = word
            gated = gated or word in _GATING
            becoming = becoming or word in _BECOMING
        rest = w[1]
    return frozenset(out)


# ── Lines phase parks that the correction layer rebuilds ───────────────────────
# A clause phase leaves as text with no typed node, which ``misparsed_shapes``
# writes back in the form phase types the same meaning elsewhere: a keyword grant
# to the permanents of one subtype you control, parked when its static parser
# fails on the line. It reads its line word by word, the subtype from the CR's
# own lists (CR 205.3).
_SUBTYPES = ARTIFACT_TYPES | ENCHANTMENT_TYPES | CREATURE_TYPES


def _subtype(s: str) -> tuple[str, str] | None:
    """A subtype by its word, singular ("Lhurgoyf") or with a plural "s"
    ("Auras"), in phase's spelling (``Aura``, ``Assembly-Worker``). An
    irregular plural ("Elves") or a two-word subtype ("Time Lord") is not read."""
    w = _WORD.run(s)
    if w is None:
        return None
    word = comb.norm_word(w[0])
    for stem in (word, word.removesuffix("s")):
        if stem in _SUBTYPES:
            return ("-".join(p.capitalize() for p in stem.split("-")), w[1])
    return None


_SUBTYPE = comb.Parser(_subtype)
# "Auras attached to permanents you control", "Equipment you control".
_YOUR_SUBTYPE = comb.seq3(
    _SUBTYPE,
    comb.opt(comb.phrase({"attached"}, {"to"}, {"permanents"})),
    comb.phrase({"you"}, {"control"}),
).map(lambda r: r[0])


def subtype_keyword_grant(text: str) -> tuple[str, frozenset[str]] | None:
    """``(subtype, keywords)`` for a line granting keywords, and nothing else,
    to the permanents of one subtype you control: "Auras attached to
    permanents you control have umbra armor" (Umbra Mystic). ``None`` for any
    other line, one that also pumps or conditions the grant included."""
    s = _FAILED_PREFIX.sub("", text).strip()
    subject = _YOUR_SUBTYPE.run(s)
    if subject is None:
        return None
    grant = _GRANT.run(subject[1])
    if grant is None or grant[1].strip(" .") or not grant[0]:
        return None
    return subject[0], frozenset(grant[0])


# "Whenever you attack a player with one or more equipped creatures" (Akiri,
# Fearless Voyager): the clause phase leaves in an ``Unknown`` trigger mode.
_ATTACK_WITH_ATTACHED = comb.seq3(
    comb.phrase({"when", "whenever"}, {"you"}, {"attack"}),
    comb.opt(comb.phrase({"a"}, {"player"})),
    comb.preceded(
        comb.phrase({"with"}, {"one"}, {"or"}, {"more"}),
        comb.seq2(comb.keyword({"equipped", "enchanted"}), comb.keyword({"creatures"})),
    ),
)


def attached_attackers_kind(text: str) -> str | None:
    """``"Equipment"`` / ``"Aura"`` for a trigger line whose event is your
    attack with one or more equipped / enchanted creatures, and nothing more
    (CR 301.5, 303.4: an equipped creature has an Equipment attached, an
    enchanted one an Aura); else ``None``."""
    r = _ATTACK_WITH_ATTACHED.run(text.strip())
    if r is None or r[1].strip(" ,."):
        return None
    return "Equipment" if r[0][2][0] == "equipped" else "Aura"


# ── A pump phase parks ─────────────────────────────────────────────────────────
# "<who> gets +X/+0 until end of turn, where X is …": phase parks the binding and
# drops the pump it binds (a ``where_x_binding`` residue). ``misparsed_shapes``
# writes the pump back as the ``Pump`` / ``PumpAll`` phase types for the same
# words with an X it can resolve. Read word by word: who gets it, by how much.
PumpRecipient = Literal[
    "self", "it", "those", "attached", "group", "that", "target", "chosen"
]


@dataclass(frozen=True)
class PumpSubject:
    """Who a parked pump lands on: the card itself ("~ gets"), a pronoun ("it
    gets", "those creatures get" — the caller knows what its clause's "it" and
    "those" are), the creature an Equipment or Aura is attached to
    (``attachment``: ``"EquippedBy"`` / ``"EnchantedBy"``), or a group of
    creatures (``subtype``, ``yours``, ``other``, ``attacking`` narrow it).
    :func:`split_pump` reads three more: a creature an earlier instruction or
    the trigger names ("that creature", "That Elf": ``"that"``), a targeted one
    ("target creature an opponent controls", "up to one target Soldier":
    ``"target"``, with ``opponents`` and ``up_to``), and "the chosen creatures"
    (``"chosen"``). :func:`perpetual_change` reads a group of one creature type
    by its plural ("other Dinosaurs you control") and one of the type chosen as
    the card entered ("of the chosen type": ``chosen_type``)."""

    recipient: PumpRecipient
    attachment: str | None = None
    subtype: str | None = None
    yours: bool = False
    other: bool = False
    attacking: bool = False
    opponents: bool = False
    up_to: bool = False
    chosen_type: bool = False


@dataclass(frozen=True)
class ParkedPump:
    """A pump a parked clause states: who gets it and by how much, the signed
    amounts as written ("+X", "+0", "-1")."""

    subject: PumpSubject
    power: str
    toughness: str
    until_end_of_turn: bool


_PT_WORD_RX = re.compile(r"([+-](?:\d+|X))/([+-](?:\d+|X))[.,]?", re.IGNORECASE)
#: Where a sentence stops being instructions and binds its X ("…, where X is …").
WHERE_X_BINDING_RX = re.compile(r",?\s*\bwhere X is\b", re.IGNORECASE)
#: Where a sentence starts inside a description: after "." or ":" and a space.
SENTENCE_BREAK_RX = re.compile(r"[.:]\"?\s+")


def binding_sentence(residue: str, description: str) -> str | None:
    """The sentence a ``where_x_binding`` residue was cut from: in the
    description that holds it, the text from the last sentence break before the
    residue's first verbatim occurrence through the residue's end — "Whenever
    equipped creature deals combat damage to a player, it connives X, where X
    is …" (Mask of the Schemer). ``None`` when the description doesn't hold the
    residue verbatim."""
    at = description.find(residue) if residue else -1
    if at < 0:
        return None
    start = max(
        (m.end() for m in SENTENCE_BREAK_RX.finditer(description, 0, at)), default=0
    )
    return description[start : at + len(residue)]


def instruction_words(text: str) -> list[str]:
    """``text``'s words up to its "…, where X is …" binding, if any: the
    instructions, never the words that bind their X."""
    binding = WHERE_X_BINDING_RX.search(text)
    return (text[: binding.start()] if binding else text).split()


def _outside_quotes(words: list[str]) -> Iterator[int]:
    """The index of each word outside a quoted ability (a granted ability's own
    words are never the clause's)."""
    quoted = False
    for i, word in enumerate(words):
        if not quoted:
            yield i
        quoted ^= word.count('"') % 2 == 1


def _pump_verbs(words: list[str]) -> Iterator[int]:
    """The index of each "get(s) ±N/±M" outside a quoted ability, in order."""
    for i in _outside_quotes(words):
        if (
            i + 1 < len(words)
            and comb.norm_word(words[i]) in ("get", "gets")
            and _PT_WORD_RX.fullmatch(words[i + 1])
        ):
            yield i


def _conditioned(words: list[str]) -> bool:
    """Whether a clause carries a condition ("if …", "unless …")."""
    return any(comb.norm_word(w) in ("if", "unless") for w in words)


def _split_and(words: list[str]) -> list[list[str]]:
    """``words`` split at each "and" (the "and" dropped)."""
    parts: list[list[str]] = [[]]
    for word in words:
        if comb.norm_word(word) == "and":
            parts.append([])
        else:
            parts[-1].append(word)
    return parts


_UNTIL_END_OF_TURN = comb.phrase({"until"}, {"end"}, {"of"}, {"turn"})
_ATTACHED_CREATURE = comb.seq2(
    comb.keyword({"equipped", "enchanted"}), comb.keyword({"creature"})
).map(lambda r: "EquippedBy" if r[0] == "equipped" else "EnchantedBy")
# "creatures you control", "other creatures you control", "attacking creatures",
# "Ally creatures you control", "each other creature you control".
_PUMPED_GROUP = comb.seq(
    comb.opt(comb.keyword({"each", "all"})),
    comb.opt(comb.keyword({"other"})),
    comb.opt(comb.keyword({"attacking"})),
    comb.opt(_SUBTYPE),
    comb.keyword({"creature", "creatures"}),
    comb.opt(comb.phrase({"you"}, {"control"})),
)


def _pump_subject(subject: str) -> PumpSubject | None:
    """The :class:`PumpSubject` a pump's subject words name, or ``None`` for a
    subject this grammar doesn't read."""
    words = [comb.norm_word(w) or w for w in subject.split()]
    if words in (["~"], ["it"]):
        return PumpSubject("self" if words == ["~"] else "it")
    if words in (["those", "creatures"], ["they"]):
        return PumpSubject("those")
    attached = _ATTACHED_CREATURE.run(subject)
    if attached is not None and not attached[1].strip():
        return PumpSubject("attached", attachment=attached[0])
    group = _PUMPED_GROUP.run(subject)
    if group is None or group[1].strip():
        return None
    _each, other, attacking, subtype, _creatures, yours = group[0]
    return PumpSubject(
        "group",
        subtype=subtype,
        yours=yours is not None,
        other=other is not None,
        attacking=attacking is not None,
    )


def _instruction_start(words: list[str], verb: int) -> int:
    """Where the subject of the verb at ``verb`` starts: back to the start of
    its instruction, a clause break or "then"."""
    start = verb
    while start > 0 and not (
        words[start - 1][-1] in ",.:;" or comb.norm_word(words[start - 1]) == "then"
    ):
        start -= 1
    return start


def pumped_subject(text: str) -> PumpSubject | None:
    """Who the one pump a sentence states outside any quoted ability lands
    on, whatever follows it: "Target player creates X 2/2 black Zombie
    creature tokens, then up to one target creature gets -1/-1 until end of
    turn for each Zombie that player controls" (Dark Salvation: up to one
    target creature). ``None`` for a sentence with no pump or more than one,
    or a subject :func:`split_pump` does not read."""
    words = instruction_words(text)
    verbs = list(_pump_verbs(words))
    if len(verbs) != 1:
        return None
    return _split_subject(
        " ".join(words[_instruction_start(words, verbs[0]) : verbs[0]])
    )


def parked_pump(text: str) -> ParkedPump | None:
    """The pump a sentence's last instruction states, and nothing more: "Whenever
    ~ attacks or blocks, it gets +X/+X until end of turn, where X is …" (Freelance
    Muscle), "{2}: Until end of turn, equipped creature gets +X/+0, where X is …"
    (Bronze Cudgels), "Attacking creatures get +X/+0 until end of turn, where X
    is …" (Pack Attack), "Those creatures get +1/+1 until end of turn" (Gideon,
    Martial Paragon), "Target creature gets -X/-X until end of turn, where X is
    …" (Foul Renewal: :func:`target_subject`). ``None`` for a sentence with
    no pump, a pump that also grants ("… and gains haste") or is conditioned
    ("if …, ~ gets +1/+1"), or a subject this grammar doesn't read (CR 613.4c:
    an effect that modifies power and/or toughness)."""
    words = instruction_words(text)
    verbs = list(_pump_verbs(words))
    if not verbs:
        return None
    verb = verbs[-1]
    amounts = _PT_WORD_RX.fullmatch(words[verb + 1])
    assert amounts is not None
    start = _instruction_start(words, verb)
    said = " ".join(words[start:verb])
    # a targeted creature too ("Target creature gets -X/-X until end of turn,
    # where X is …" — Foul Renewal), read as :func:`split_pump` reads one
    subject = _pump_subject(said) or target_subject(said)
    if subject is None:
        return None
    # A condition on the pump ("if your team controls another Warrior, ~ gets
    # +1/+1 …") is more than a pump: its sentence up to the subject may hold a
    # trigger or a cost, never an "if".
    sentence = start
    while sentence > 0 and words[sentence - 1][-1] not in ".:":
        sentence -= 1
    if any(comb.norm_word(w) in ("if", "unless") for w in words[sentence:start]):
        return None
    tail = " ".join(words[verb + 2 :])
    after = _UNTIL_END_OF_TURN.run(tail) if tail else None
    if tail and (after is None or after[1].strip(" .")):
        return None
    lead = " ".join(words[max(0, start - 4) : start])
    before = _UNTIL_END_OF_TURN.run(lead) if start >= 4 else None
    return ParkedPump(
        subject,
        power=amounts.group(1),
        toughness=amounts.group(2),
        until_end_of_turn=after is not None or before is not None,
    )


def static_pump_line(text: str) -> ParkedPump | None:
    """The pump a static line states of the creature an Aura or Equipment is
    attached to by an X it binds, and nothing more: "Enchanted creature gets
    -X/-X, where X is …" (Death's Approach), a line phase's static parser
    failed on (its diagnostic prefix dropped). The line opens on its subject
    (no "For each …" before it), states no duration, no condition, no grant,
    and at least one of its amounts is the X; ``None`` for any other line (CR
    613.4c: an effect that modifies power and/or toughness)."""
    line = _FAILED_PREFIX.sub("", text).strip()
    words = instruction_words(line)
    verbs = list(_pump_verbs(words))
    if len(verbs) != 1:
        return None
    verb = verbs[0]
    subject = _pump_subject(" ".join(words[:verb]))
    if subject is None or subject.recipient != "attached":
        return None
    if words[verb + 2 :] or _conditioned(words):
        return None
    amounts = _PT_WORD_RX.fullmatch(words[verb + 1])
    assert amounts is not None
    power, toughness = amounts.group(1), amounts.group(2)
    if "X" not in (power[1:].upper(), toughness[1:].upper()):
        return None
    return ParkedPump(
        subject, power=power, toughness=toughness, until_end_of_turn=False
    )


# ── A pump beside another instruction, or a perpetual one ──────────────────────
# "return ~ from your graveyard to the battlefield tapped and it perpetually gets
# +1/+0" (Benalish Partisan), "draw X cards and the chosen creatures get +X/+X and
# gain trample" (Spry and Mighty), "~ and that creature perpetually get +1/+1"
# (Leaf-Leap Guide), "Equipped creature gets +2/+1 and has \"…\"" (Heartseeker).
# Read word by word, like :func:`parked_pump`: who gets it (each of a subject's
# conjuncts), by how much, what comes before it in its clause and what after.
_THAT_OBJECT = comb.preceded(
    comb.keyword({"that"}),
    comb.alt(comb.value(None, comb.keyword({"creature"})), _SUBTYPE),
)
_TARGET_OBJECT = comb.seq(
    comb.opt(comb.phrase({"up"}, {"to"}, {"one"})),
    comb.keyword({"target"}),
    comb.alt(comb.value(None, comb.keyword({"creature"})), _SUBTYPE),
    comb.opt(
        comb.alt(
            comb.value("you", comb.phrase({"you"}, {"control"})),
            comb.value("opponent", comb.phrase({"an"}, {"opponent"}, {"controls"})),
        )
    ),
)
_CHOSEN_OBJECTS = comb.phrase({"the"}, {"chosen"}, {"creatures"})


def target_subject(subject: str) -> PumpSubject | None:
    """The targeted creature a pump's subject words name, and nothing more
    ("target creature", "target creature an opponent controls", "up to one
    target Soldier": recipient ``"target"``), or ``None``."""
    target = _TARGET_OBJECT.run(subject)
    if target is None or target[1].strip():
        return None
    up_to, _target, subtype, whose = target[0]
    return PumpSubject(
        "target",
        subtype=subtype,
        yours=whose == "you",
        opponents=whose == "opponent",
        up_to=up_to is not None,
    )


#: The words a conjunct naming cards starts with: a card is not a creature on the
#: battlefield ("that Dragon card", "a random Elf creature card in your hand").
_CARD_DETERMINERS = frozenset({"a", "an", "the", "that", "those", "each", "all"})


def _split_subject(subject: str) -> PumpSubject | None:
    """A :func:`_pump_subject`, or one of the three :class:`PumpSubject` reads
    :func:`split_pump` adds; ``None`` for words naming none."""
    if (read := _pump_subject(subject)) is not None:
        return read
    that = _THAT_OBJECT.run(subject)
    if that is not None and not that[1].strip():
        return PumpSubject("that", subtype=that[0])
    if (target := target_subject(subject)) is not None:
        return target
    chosen = _CHOSEN_OBJECTS.run(subject)
    if chosen is not None and not chosen[1].strip():
        return PumpSubject("chosen")
    return None


def _names_cards(words: list[str]) -> bool:
    norm = [comb.norm_word(w) for w in words]
    return (
        bool(norm)
        and norm[0] in _CARD_DETERMINERS
        and bool({"card", "cards"} & set(norm))
    )


def _conjuncts(parts: list[list[str]]) -> tuple[PumpSubject | None, ...] | None:
    """Each conjunct of a subject read: a :class:`PumpSubject`, or ``None`` for
    one naming cards. ``None`` when a conjunct is neither."""
    out: list[PumpSubject | None] = []
    for words in parts:
        if _names_cards(words):
            out.append(None)
            continue
        read = _split_subject(" ".join(words)) if words else None
        if read is None:
            return None
        out.append(read)
    return tuple(out)


@dataclass(frozen=True)
class SplitPump:
    """A pump a parked clause states beside the rest of it: what comes first
    (``lead``, the instruction before it in its clause: "" when the pump opens
    the clause), who gets it (``subjects``, one per conjunct: ``None`` for
    cards), by how much (signed as written), whether ``perpetual``-ly, the
    keywords it grants with the pump ("and gains flying", in the keyword
    vocabulary's spelling), anything else after it (``rider``: a quoted ability
    it gains or has, or a grant the grammar can't read whole), and whether
    until end of turn."""

    lead: str
    subjects: tuple[PumpSubject | None, ...]
    power: str
    toughness: str
    perpetual: bool
    keywords: tuple[str, ...]
    rider: str
    until_end_of_turn: bool


_QUOTED_RIDER_RX = re.compile(r'^and (?:has|gains?) "', re.IGNORECASE)
_GRANT_RIDER_RX = re.compile(r"^and (?:has|gains?)\b", re.IGNORECASE)


def split_pump(text: str) -> SplitPump | None:
    """The pump a parked clause states outside any quoted ability, read with
    what surrounds it (:class:`SplitPump`). ``None`` for a clause with no pump,
    a pump with a condition ("it perpetually gets +1/+0 if it has the same name
    as …" — Mace of Disruption), a subject this grammar doesn't read, or words
    after the pump other than a keyword grant, a quoted ability or a duration
    (CR 613.4c: an effect that modifies power and/or toughness)."""
    words = instruction_words(text)
    verb = next(_pump_verbs(words), None)
    if verb is None:
        return None
    amounts = _PT_WORD_RX.fullmatch(words[verb + 1])
    assert amounts is not None
    end = verb
    perpetual = end > 0 and comb.norm_word(words[end - 1]) == "perpetually"
    if perpetual:
        end -= 1
    if end > 0 and comb.norm_word(words[end - 1]) == "each":
        end -= 1
    start = end
    while start > 0 and not (
        words[start - 1][-1] in ",.:;" or comb.norm_word(words[start - 1]) == "then"
    ):
        start -= 1
    if _conditioned(words):
        return None
    parts = _split_and(words[start:end])
    lead = ""
    subjects = _conjuncts(parts)
    if subjects is None:
        subjects = _conjuncts(parts[-1:])
        lead = " and ".join(" ".join(p) for p in parts[:-1])
        if subjects is None or not all(parts[:-1]):
            return None
    tail = " ".join(words[verb + 2 :]).strip(" .")
    keywords: list[str] = []
    rider = ""
    eot = _UNTIL_END_OF_TURN.run(tail) if tail else None
    if eot is not None:
        tail = eot[1].strip(" .")
    if tail and _QUOTED_RIDER_RX.match(tail):
        rider, tail = tail, ""
    elif tail:
        grant = _GRANT.run(tail.removeprefix("and ").strip())
        rest = grant[1].strip(" .") if grant is not None else tail
        if rest and (after := _UNTIL_END_OF_TURN.run(rest)) is not None:
            eot, rest = after, after[1].strip(" .")
        if grant is not None and all(grant[0]) and not rest:
            keywords = list(grant[0])
        elif _GRANT_RIDER_RX.match(tail):
            # a grant this grammar can't read whole ("and gains reach, trample,
            # and ward {2}" — Wilson, Majestic Bear): the caller keeps it
            # parked beside the pump
            rider = tail
        else:
            return None
        tail = ""
    lead_words = words[max(0, start - 4) : start]
    before = _UNTIL_END_OF_TURN.run(" ".join(lead_words)) if start >= 4 else None
    return SplitPump(
        lead=lead,
        subjects=subjects,
        power=amounts.group(1),
        toughness=amounts.group(2),
        perpetual=perpetual,
        keywords=tuple(keywords),
        rider=rider,
        until_end_of_turn=eot is not None or before is not None,
    )


#: Verbs that move a card between zones: a lead using one on the card takes it
#: away (CR 400.7: it becomes a new object), unless it returns it to the
#: battlefield.
_ZONE_MOVING_VERBS = frozenset(
    {
        "return",
        "returns",
        "exile",
        "exiles",
        "sacrifice",
        "sacrifices",
        "destroy",
        "destroys",
        "put",
        "puts",
        "shuffle",
        "shuffles",
        "discard",
        "discards",
        "mill",
        "mills",
    }
)
LeadPlace = Literal["returned", "away", "unmoved"]


@dataclass(frozen=True)
class LeadObject:
    """The card a pump's lead instruction names ("~", or "it") and where the
    lead leaves it: put onto the battlefield (``"returned"``), moved elsewhere
    (``"away"``), or not moved (``"unmoved"``: "~ can't be blocked this turn")."""

    who: Literal["self", "it"]
    place: LeadPlace


def lead_object(lead: str) -> LeadObject | None:
    """What a :class:`SplitPump`'s ``lead`` does with the card its later "it"
    names: "return ~ from your graveyard to the battlefield tapped" (Benalish
    Partisan) and "return it to the battlefield" (Managorger Phoenix) put it
    onto the battlefield; "return ~ to its owner's hand", "exile ~", "sacrifice
    it" take it away; "~ can't be blocked this turn" (Hurkyl's Prodigy) leaves it
    where it is. ``None`` for a lead naming no such object, or one this grammar
    doesn't read."""
    words = [comb.norm_word(w) or w for w in lead.split()]
    if len(words) >= 2 and words[0] in _ZONE_MOVING_VERBS and words[1] in ("~", "it"):
        who: Literal["self", "it"] = "self" if words[1] == "~" else "it"
        if words[0] not in ("return", "returns"):
            return LeadObject(who, "away")
        rest = words[2:]
        if rest[:3] == ["from", "your", "graveyard"]:
            rest = rest[3:]
        on = rest in (
            ["to", "the", "battlefield"],
            ["to", "the", "battlefield", "tapped"],
        )
        return LeadObject(who, "returned" if on else "away")
    if words[:1] == ["~"] and not _ZONE_MOVING_VERBS & set(words):
        return LeadObject("self", "unmoved")
    return None


# ── A perpetual change to cards, or to a group on the battlefield ────────────────
# "creature cards in your graveyard perpetually get +1/+1" (Feed the Bog), "a
# random creature card in your hand perpetually gets +X/+X, where X is …" (Golden
# Sidekick), "the topmost creature card in your library …" (Dalkovan Outrider),
# "all cards you own named Unbreakable Remnant …", "creatures you control
# perpetually get +1/+1" (Legion of Clay), "other creatures you control and
# creature cards in your hand …" (Lae'zel, Primal Warrior), "It perpetually gains
# trample and gets +X/+X" (Dina, Flesh Sower). "Perpetually" is an Arena-only
# (Alchemy) mechanic outside the Comprehensive Rules; the repo's digital
# supplement, DD1.1: "A perpetual effect modifies a specific card permanently for
# the rest of the game, regardless of zone changes". Read word by word, like
# :func:`split_pump`.

#: The zones a card group can name, in phase's spelling.
_CARD_ZONES = {"hand": "Hand", "graveyard": "Graveyard", "library": "Library"}

CardPick = Literal["all", "random", "topmost"]


@dataclass(frozen=True)
class CardGroup:
    """Cards outside the battlefield a perpetual change names: those in one or
    more of your zones (``zones``: "creature cards in your hand and graveyard"),
    every card you own, in any zone (``owned``: "all cards you own named …"),
    and whether all of them, one at random ("a random creature card in your
    hand") or the topmost ("the topmost creature card in your library").

    The cards' own filter is read too, which matters for the cards you own
    (whose change reaches your permanents of them on the battlefield as well):
    the card types and subtype before "card(s)" (``card_types``, ``subtype``: "artifact
    creature cards", "Spacecraft cards"), "with mana value N or less"
    (``mana_value_max``), "named …" (``named``). ``filter_read`` is whether
    every word of it was read."""

    zones: tuple[str, ...] = ()
    owned: bool = False
    pick: CardPick = "all"
    card_types: tuple[str, ...] = ()
    subtype: str | None = None
    mana_value_max: int | None = None
    named: str | None = None
    filter_read: bool = True


@dataclass(frozen=True)
class CardAnaphor:
    """A card an earlier instruction named, which the caller locates: "that
    Dragon card" after a seek (``"that"``), "the duplicate" / "those
    duplicates" after a conjure (``"duplicate"``)."""

    word: Literal["that", "duplicate"]


PerpetualSubject = PumpSubject | CardGroup | CardAnaphor


@dataclass(frozen=True)
class PerpetualChange:
    """A perpetual power/toughness change a parked clause states: who gets it,
    one entry per conjunct (a :class:`PumpSubject` on the battlefield — or the
    caller's "it" —, a :class:`CardGroup`, a :class:`CardAnaphor`), and by how
    much, signed as written ("+X", "+0", "-2")."""

    subjects: tuple[PerpetualSubject, ...]
    power: str
    toughness: str

    @property
    def raises(self) -> bool:
        """Whether it raises power or toughness: an amount signed "+" that isn't
        "+0" ("+1/-1" does; "-2/-0" and "+0/-1" don't) — the written form of
        ``crosswalk.pump_raises``'s rule for a typed amount."""
        return any(
            a.startswith("+") and a != "+0" for a in (self.power, self.toughness)
        )


def _zone_list(words: list[str]) -> tuple[str, ...] | None:
    """The zones "hand, library, and graveyard" names (norm words), or ``None``
    for words that are not a zone list."""
    zones = [_CARD_ZONES.get(w) for w in words if w != "and"]
    if not zones or None in zones:
        return None
    return tuple(z for z in zones if z is not None)


#: The card types a card group's filter can name.
_GROUP_CARD_TYPES = frozenset(
    {"artifact", "battle", "creature", "enchantment", "land", "planeswalker"}
)
#: The words before a card group's filter that pick its cards, not filter them.
_GROUP_DETERMINERS = frozenset({"a", "all", "each", "random", "the", "topmost"})


def _group_filter(head: list[str], tail: list[str], raw_tail: list[str]) -> dict:
    """A card group's own filter (:class:`CardGroup`'s ``card_types`` …
    ``filter_read``), from the words before "card(s)" and after it (norm
    words; ``raw_tail`` as written, for a name)."""
    read: dict = {"card_types": (), "subtype": None, "filter_read": True}
    types: list[str] = []
    for w in head:
        if w in _GROUP_DETERMINERS:
            continue
        if w in _GROUP_CARD_TYPES:
            types.append(w.capitalize())
        elif (sub := _subtype(w)) is not None and read["subtype"] is None:
            read["subtype"] = sub[0]
        else:
            read["filter_read"] = False
    read["card_types"] = tuple(types)
    for i, w in enumerate(tail):
        if (
            tail[i : i + 3] == ["with", "mana", "value"]
            and tail[i + 4 : i + 6] == ["or", "less"]
            and tail[i + 3 : i + 4]
            and tail[i + 3].isdigit()
        ):
            read["mana_value_max"] = int(tail[i + 3])
        elif w == "named" and raw_tail[i + 1 :]:
            read["named"] = " ".join(raw_tail[i + 1 :]).rstrip(".,")
    return read


def _card_group(
    words: list[str], raw: list[str] | None = None
) -> CardGroup | CardAnaphor | None:
    """The cards a conjunct names (norm words; ``raw`` as written), or ``None``
    for words naming no cards this grammar reads. The words between the
    determiner and "card(s)" are the cards' filter (types, a subtype), and after
    it "of that type", "of the chosen type", "with mana value N or less",
    "named …" narrow it further: none changes where the cards are, and the
    filter is read for the cards you own (:func:`_group_filter`)."""
    raw = raw if raw is not None else words
    if words in (["the", "duplicate"], ["those", "duplicates"]):
        return CardAnaphor("duplicate")
    if "card" not in words and "cards" not in words:
        return None
    noun = max(i for i, w in enumerate(words) if w in ("card", "cards"))
    head, tail = words[:noun], words[noun + 1 :]
    pick: CardPick = "all"
    if head[:2] == ["a", "random"]:
        pick = "random"
    elif head[:2] == ["the", "topmost"]:
        pick = "topmost"
    elif head[:1] == ["that"]:
        return CardAnaphor("that") if not tail else None
    zones: tuple[str, ...] = ()
    owned = False
    for i, w in enumerate(tail):
        if tail[i : i + 2] == ["you", "own"]:
            owned = True
        elif w == "in" and tail[i + 1 : i + 2] == ["your"]:
            found = _zone_list(tail[i + 2 :])
            if found is None:
                return None
            zones = found
            break
    if pick != "all" and len(zones) != 1:
        return None
    return CardGroup(
        zones=zones,
        owned=owned,
        pick=pick,
        **_group_filter(head, tail, raw[noun + 1 :]),
    )


def _team_group(words: list[str]) -> PumpSubject | None:
    """A group of your creatures on the battlefield (norm words): "creatures you
    control", "other creatures you control", "other creatures you control of
    the chosen type", "other Dinosaurs you control". ``None`` for any other
    words."""
    rest = list(words)
    if rest[:1] in (["each"], ["all"]):
        rest = rest[1:]
    other = rest[:1] == ["other"]
    rest = rest[1:] if other else rest
    subtype = None
    if rest and rest[0] not in ("creature", "creatures"):
        read = _subtype(rest[0])
        if read is None:
            return None
        subtype = read[0]
        rest = rest[1:]
        if rest[:1] in (["creature"], ["creatures"]):
            rest = rest[1:]
    elif rest[:1] in (["creature"], ["creatures"]):
        rest = rest[1:]
    else:
        return None
    if rest[:2] != ["you", "control"]:
        return None
    rest = rest[2:]
    chosen = rest == ["of", "the", "chosen", "type"]
    if rest and not chosen:
        return None
    return PumpSubject(
        "group", subtype=subtype, yours=True, other=other, chosen_type=chosen
    )


def _perpetual_conjuncts(words: list[str]) -> tuple[PerpetualSubject, ...] | None:
    """Each conjunct of a perpetual change's subject (raw words): split at
    "and", a part that opens with a zone ("… in your hand and library") joined
    back to the one before it, and a card group that names no zone taking the
    next one's ("all artifact creature cards and Spacecraft cards you own")."""
    joined: list[list[str]] = []
    for part in _split_and(words):
        if joined and part and comb.norm_word(part[0]) in _CARD_ZONES:
            joined[-1] = [*joined[-1], "and", *part]
        else:
            joined.append(part)
    reads: list[PerpetualSubject] = []
    for part in joined:
        norm = [comb.norm_word(w) or w for w in part]
        if not norm:
            return None
        read = (
            _card_group(norm, part)
            or _team_group(norm)
            or _split_subject(" ".join(part))
        )
        if read is None:
            return None
        reads.append(read)
    for i in range(len(reads) - 2, -1, -1):
        here, after = reads[i], reads[i + 1]
        if (
            isinstance(here, CardGroup)
            and not here.zones
            and not here.owned
            and isinstance(after, CardGroup)
        ):
            reads[i] = replace(here, zones=after.zones, owned=after.owned)
    if any(isinstance(r, CardGroup) and not (r.zones or r.owned) for r in reads):
        return None
    return tuple(reads)


#: The lead-ins a parked clause's sentence may open with before its subject: a
#: chapter, an ability word, a cost, a trigger, a duration.
_CLAUSE_LEAD = comb.many(
    comb.preceded(
        comb.ws(),
        comb.alt(
            _CHAPTER_PREFIX,
            _ABILITY_WORD_PREFIX,
            _COST_PREFIX,
            _LOYALTY_PREFIX,
            _TRIGGER_PREFIX,
            _DURATION_PREFIX,
        ),
    )
)


def residue_clause(residue: str, description: str) -> str:
    """The clause a residue was cut from, from its subject: in the description
    that holds it, the sentence through the residue's end (as
    :func:`binding_sentence` finds it) with the trigger, cost or duration it
    opens with peeled — phase cut "At the beginning of your end step, creatures
    you control and creature cards in your hand, library, and graveyard
    perpetually get +1/+1" (Arming Gala) to "library, and graveyard perpetually
    get +1/+1". The residue itself when the description doesn't hold it."""
    sentence = binding_sentence(residue, description)
    if sentence is None:
        return residue
    peeled = _CLAUSE_LEAD.run(sentence)
    return peeled[1].strip() if peeled is not None else sentence


def perpetual_change(text: str) -> PerpetualChange | None:
    """The perpetual power/toughness change a parked clause states, its subject
    opening the clause (:class:`PerpetualChange`): "Creature cards in your
    graveyard perpetually get +1/+1", "~ and that Dragon card each perpetually
    get +1/+1", "It perpetually gets +1/+1 and perpetually gains \"…\"",
    "that card perpetually incorporates {1}{G} and gets +4/+4". ``None`` for a
    clause with no perpetual change outside a quoted ability, a condition ("…
    if it has the same name as …" — Mace of Disruption), or a subject this
    grammar doesn't read."""
    words = instruction_words(text)
    if _conditioned(words):
        return None
    perpetually = next(
        (
            i
            for i in _outside_quotes(words)
            if comb.norm_word(words[i]) == "perpetually"
        ),
        None,
    )
    verb = (
        next((i for i in _pump_verbs(words) if i > perpetually), None)
        if perpetually is not None
        else None
    )
    if perpetually is None or verb is None:
        return None
    amounts = _PT_WORD_RX.fullmatch(words[verb + 1])
    assert amounts is not None
    subject = words[:perpetually]
    if subject and comb.norm_word(subject[-1]) == "each":
        subject = subject[:-1]
    subjects = _perpetual_conjuncts(subject) if subject else None
    if subjects is None:
        return None
    return PerpetualChange(subjects, amounts.group(1), amounts.group(2))


def parked_perpetual_change(residue: str, description: str) -> PerpetualChange | None:
    """The :func:`perpetual_change` a residue states, read from its own text
    when that opens with the subject, else from the clause the description holds
    it in (:func:`residue_clause`: Arming Gala's "library, and graveyard
    perpetually get +1/+1")."""
    return perpetual_change(residue) or perpetual_change(
        residue_clause(residue, description)
    )


#: Where a parked instruction moves the cards it names: a conjure "into exile",
#: "onto the top of your library", "into your hand"; a shuffle "into your
#: library".
_MOVE_ZONES = (
    (("into", "exile"), "Exile"),
    (("into", "your", "hand"), "Hand"),
    (("of", "your", "library"), "Library"),
    (("into", "your", "library"), "Library"),
)
#: The words a parked shuffle names the cards an earlier instruction made by.
_MOVED_ANAPHORS = frozenset({"it", "them", "those", "that", "the"})


def parked_move_zone(text: str) -> str | None:
    """The zone a parked instruction moves its cards into: the cards a conjure
    makes ("conjure X duplicates of it into exile" — Gyox, Brutal Carnivora;
    "Conjure a duplicate of … onto the top of your library" — Pampered
    Loamfrill), or the ones an earlier instruction named, shuffled into a
    library ("shuffle those duplicates into your library" — Gyox). ``None`` for
    any other clause, or one naming no zone this grammar reads."""
    words = [comb.norm_word(w) for w in text.split()]
    if not words or words[0] not in ("conjure", "shuffle"):
        return None
    if words[0] == "shuffle" and words[1:2] and words[1] not in _MOVED_ANAPHORS:
        return None
    found = {
        zone
        for i in range(len(words))
        for phrase, zone in _MOVE_ZONES
        if tuple(words[i : i + len(phrase)]) == phrase
    }
    return found.pop() if len(found) == 1 else None


#: A drafted card, as a parked draft into your hand states it whole: "draft a
#: card from ~'s spellbook" (DD6.1 of the rules file's digital supplement: the
#: player selects one of three cards from the card's spellbook).
_DRAFT_A_CARD = ("draft", "a", "card", "from", "s", "spellbook")
#: The head of a parked conjure of one duplicate, and the words that may name
#: the object an earlier instruction of the same ability names: phase types
#: "conjure a duplicate of it / that card / that creature" as a duplicate of
#: its ``ParentTarget`` (Grave Choice after a sacrifice, Holographic Double
#: after a choice). Anything else ("of the top card of their library", "of a
#: random creature card", "of each of those cards", "of another target
#: creature") is no conjure this reader reads.
_CONJURE_A_DUPLICATE = ("conjure", "a", "duplicate", "of")
_CONJURED_ANAPHORS = frozenset(
    {
        ("it",),
        ("that", "card"),
        ("that", "creature"),
        ("that", "permanent"),
        ("the", "chosen", "creature"),
        ("the", "sacrificed", "creature"),
    }
)


@dataclass(frozen=True)
class ParkedConjure:
    """A parked conjure or draft into your hand (:func:`parked_conjure`): which
    of the two, and the cards a ", then discard ..." after it takes (0 for
    none)."""

    verb: Literal["conjure", "draft"]
    discards: int


def parked_conjure(text: str) -> ParkedConjure | None:
    """The conjure or draft a parked clause is, where the clause is that
    instruction in the imperative (you conjure, you draft) into your hand and
    nothing more: "draft a card from ~'s spellbook" (Key to the Archive), a
    "conjure a duplicate of" one object an earlier instruction names "into your
    hand" (:data:`_CONJURED_ANAPHORS`; the zone read by
    :func:`parked_move_zone`), either with a ", then discard a card" after it
    (:func:`parked_discard_count`). ``None`` for anything else: another
    player's ("that player conjures ... into their hand", "target opponent
    drafts"), another zone, a random or named card, several objects, a lead
    instruction or a choice before it, a rider after it."""
    head, then, tail = text.strip().rstrip(".").partition(", then ")
    discards = parked_discard_count(tail) if then else 0
    if discards is None:
        return None
    words = tuple(comb.norm_word(w) for w in head.split())
    if words == _DRAFT_A_CARD:
        return ParkedConjure("draft", discards)
    lead = len(_CONJURE_A_DUPLICATE)
    if (
        words[:lead] == _CONJURE_A_DUPLICATE
        and words[-3:] == ("into", "your", "hand")
        and words[lead:-3] in _CONJURED_ANAPHORS
        and parked_move_zone(head) == "Hand"
    ):
        return ParkedConjure("conjure", discards)
    return None


#: The words that open a gate on when an ability does its work: "during an
#: opponent's turn", "if ...", "unless ...", "while ...", "only ...".
_GATE_WORDS = frozenset({"during", "if", "unless", "while", "only"})


def names_a_gate(lead: str) -> bool:
    """Whether the words that lead an instruction in its ability ("Whenever you
    cast a spell during an opponent's turn," before "draft a card ...") name a
    gate on when it happens (:data:`_GATE_WORDS`). The caller sets it against
    the gate phase's own fields carry (a trigger's ``condition`` and turn
    ``constraint``): a gate named and not carried is one phase dropped."""
    return any(comb.norm_word(w) in _GATE_WORDS for w in lead.split())


#: The words a parked prismatic rider names the card an earlier instruction
#: made by: "It perpetually gains prismatic" (Agent of Raffine), "That card
#: ...", "the duplicate ...", "That duplicate ..." (Grave Choice).
_PRISMATIC_SUBJECTS = frozenset(
    {("it",), ("that", "card"), ("the", "duplicate"), ("that", "duplicate")}
)


def gains_prismatic(text: str) -> bool:
    """Whether a parked clause is "<it / that card / the duplicate> perpetually
    gains prismatic" and nothing more (a rider of Arena's digital-only
    perpetual mechanic, DD1.1, on a card the caller locates); ``False`` for a
    clause with more after it ("... gains prismatic and \"When you cast this
    spell, ...\"")."""
    words = tuple(comb.norm_word(w) for w in text.strip().rstrip(".").split())
    return (
        words[-3:] == ("perpetually", "gains", "prismatic")
        and words[:-3] in _PRISMATIC_SUBJECTS
    )


@dataclass(frozen=True)
class VerbListPump:
    """A pump that is one item of a verb list phase parked without the list's
    subject (:func:`verb_list_pump`): who gets it and by how much, signed as
    written."""

    subject: PumpSubject
    power: str
    toughness: str


def verb_list_pump(residue: str, description: str) -> VerbListPump | None:
    """The pump among a list of instructions one subject performs, where phase
    parked the verbs ("become black, gets +1/-1, and gains \"{B}: Regenerate
    ~.\"") and left the subject only in the description ("Until end of turn,
    target creature becomes black, gets +1/-1, and gains …" — Defiling Tears).
    The pump is a list item ("gets +1/-1" after a comma, outside any quote); the
    subject is the description's words before the list's first verb, once its
    lead (a duration, a trigger, a cost) is peeled, and the rest of the
    description's clause must be the residue's words. ``None`` for anything
    else."""
    words = residue.split()
    verb = next(
        (
            i
            for i in _pump_verbs(words)
            if i > 0
            and (words[i - 1].endswith(",") or comb.norm_word(words[i - 1]) == "and")
        ),
        None,
    )
    if verb is None:
        return None
    amounts = _PT_WORD_RX.fullmatch(words[verb + 1])
    assert amounts is not None
    peeled = _CLAUSE_LEAD.run(description)
    clause = (peeled[1] if peeled is not None else description).split()
    first = comb.norm_word(words[0])
    forms = {first, f"{first}s", first.removesuffix("s")}
    at = next(
        (j for j, w in enumerate(clause) if j > 0 and comb.norm_word(w) in forms),
        None,
    )
    if at is None or [comb.norm_word(w) for w in clause[at + 1 :]] != [
        comb.norm_word(w) for w in words[1:]
    ]:
        return None
    subject = _split_subject(" ".join(clause[:at]))
    if subject is None:
        return None
    return VerbListPump(subject, amounts.group(1), amounts.group(2))


# ── A power-sized damage effect's recipient (a bite whose target phase dropped) ──


@dataclass(frozen=True)
class PowerDamageTarget:
    """The creature a "deals damage equal to its power to …" clause targets:
    its combat states ("attacking or blocking": each one an arm of phase's
    ``Or``), its subtype (``None`` for any creature), whose it is (``"You"`` /
    ``"Opponent"`` / ``None``, phase's ``controller``) and "up to one"."""

    states: tuple[str, ...]
    subtype: str | None
    controller: str | None
    up_to: bool


_POWER_DAMAGE_TO_RX = re.compile(
    r"\bdeals? damage equal to (?:its|his|her|their|that card's) power to ",
    re.IGNORECASE,
)
_POWER_DAMAGE_TARGET = comb.seq(
    comb.opt(comb.phrase({"up"}, {"to"}, {"one"})),
    comb.keyword({"target"}),
    comb.opt(
        comb.alt(
            comb.value(
                ("Attacking", "Blocking"),
                comb.phrase({"attacking"}, {"or"}, {"blocking"}),
            ),
            comb.value(("Attacking",), comb.keyword({"attacking"})),
            comb.value(("Blocking",), comb.keyword({"blocking"})),
        )
    ),
    comb.alt(comb.value(None, comb.keyword({"creature"})), _SUBTYPE),
    comb.opt(
        comb.alt(
            comb.value("You", comb.phrase({"you"}, {"control"})),
            comb.value("Opponent", comb.phrase({"an"}, {"opponent"}, {"controls"})),
            comb.value("Opponent", comb.phrase({"you"}, {"dont"}, {"control"})),
        )
    ),
)


def power_damage_target(text: str) -> PowerDamageTarget | None:
    """The target creature the one "deals damage equal to its power to …" clause
    of ``text`` names: "it deals damage equal to its power to target attacking
    or blocking creature an opponent controls" (Spirit Flare), "to target
    creature" (Crush Underfoot), "to up to one target creature" (Thorin,
    Mountain-king); "deals damage equal to that card's power to target
    creature" (Dead Reckoning: a card the ability moved). ``None`` when
    ``text`` holds no such clause, more than one,
    or a recipient that is no target creature ("to the player" — Delirium; "to
    him" — Garruk Relentless; "to that creature" — Alpha Brawl)."""
    found = list(_POWER_DAMAGE_TO_RX.finditer(text))
    if len(found) != 1:
        return None
    rest = text[found[0].end() :]
    sentence = rest.split(".", 1)[0]
    read = _POWER_DAMAGE_TARGET.run(sentence)
    if read is None or read[1].strip():
        return None
    up_to, _target, states, subtype, controller = read[0]
    return PowerDamageTarget(
        states=states or (),
        subtype=subtype,
        controller=controller,
        up_to=up_to is not None,
    )


# ── "can't be the target of [some] spells": a targeting shield ─────────────────


ShieldSubject = Literal["self", "attached", "yours", "all", "lands"]


@dataclass(frozen=True)
class TargetingShield:
    """What a "can't be the target of …" line restricts: whom it shields (the
    card itself, the creature an Aura or Equipment is attached to —
    ``attachment`` ``"EnchantedBy"`` / ``"EquippedBy"`` —, the creatures you
    control, every creature, or lands), whether spells and abilities can't target it,
    the quality the line names (``spell_quality`` for the spells, ``source_quality``
    for the abilities' sources: "black", "nongreen", "black or red", "Aura",
    "artifact"; ``""`` for any), whether every source it names is your
    opponents' (``opponents``), and whether it holds only "unless" a condition
    is met (``conditional``)."""

    subject: ShieldSubject
    attachment: str | None
    spells: bool
    abilities: bool
    spell_quality: str
    source_quality: str
    opponents: bool
    conditional: bool

    @property
    def keyword(self) -> str:
        """The protective keyword the restriction is, in phase's spelling (CR
        702.11b hexproof: "can't be the target of spells or abilities your
        opponents control"; 702.11d: "hexproof from [quality]" … "of [quality]
        spells your opponents control or abilities your opponents control from
        [quality] sources"; 702.18a shroud: "can't be the target of spells or
        abilities"): ``"HexproofFrom"`` when it stops your opponents' spells and
        abilities of a quality (theirs alone, or everyone's — Spellbane Centaur's
        blue ones, which "hexproof from" doesn't cover whole: reading it so is
        the lane's own decision), ``"Hexproof"`` when it stops your opponents' of any
        quality, ``"Shroud"`` for everyone's of any quality, ``""`` for a
        narrower restriction (spells alone, abilities alone)."""
        if not (self.spells and self.abilities):
            return ""
        if self.spell_quality or self.source_quality:
            return "HexproofFrom"
        return "Hexproof" if self.opponents else "Shroud"


_SHIELD_VERB_RX = re.compile(r"\bcan't be the targets? of\b", re.IGNORECASE)
_SHIELD_SUBJECTS: dict[tuple[str, ...], tuple[ShieldSubject, str | None]] = {
    ("~",): ("self", None),
    ("this", "creature"): ("self", None),
    ("this", "enchantment"): ("self", None),
    ("this", "permanent"): ("self", None),
    ("enchanted", "creature"): ("attached", "EnchantedBy"),
    ("equipped", "creature"): ("attached", "EquippedBy"),
    ("creatures", "you", "control"): ("yours", None),
    ("creatures",): ("all", None),
    ("lands",): ("lands", None),
    ("lands", "on", "the", "battlefield"): ("lands", None),
    ("lands", "you", "control"): ("lands", None),
}
#: A conjunct of a shield's subject naming cards in a zone ("and land cards in
#: graveyards" — Tomik, Distinguished Advokist): no permanent, so no part of
#: whom the shield protects on the battlefield.
_CARDS_IN_A_ZONE_RX = re.compile(
    r"\s+and\s+\w+ cards in (?:\w+ )?graveyards?$", re.IGNORECASE
)
_OPPONENTS_CONTROL = ("your", "opponents", "control")


def _shield_item(words: list[str]) -> tuple[str, str, bool] | None:
    """One "[quality] spells [your opponents control]" / "abilities [from
    [quality] sources] [your opponents control]" item: ``(kind, quality,
    opponents)`` where ``kind`` is ``"spells"`` / ``"abilities"``; ``None`` for
    words naming neither, or more after them."""
    if "spells" in words:
        at = words.index("spells")
        kind = "spells"
    elif "abilities" in words:
        at = words.index("abilities")
        kind = "abilities"
    else:
        return None
    quality = words[:at]
    after = words[at + 1 :]
    if kind == "abilities" and after[:1] == ["from"] and "sources" in after:
        end = after.index("sources")
        quality, after = [*quality, *after[1:end]], after[end + 1 :]
    opponents = tuple(after) == _OPPONENTS_CONTROL
    if after and not opponents:
        return None
    return kind, " ".join(quality), opponents


def targeting_shield(text: str) -> TargetingShield | None:
    """The targeting restriction a static line states and nothing more, read
    from phase's parked ``Other`` mode text: "~ can't be the target of black or
    red spells your opponents control" (Fiendslayer Paladin), "Creatures you
    control can't be the targets of blue spells or abilities from blue sources"
    (Spellbane Centaur), "Enchanted creature gets +0/+2 and can't be the target
    of spells" (Spectral Shield: the restriction's own subject is the line's),
    "~ can't be the target of spells unless it attacked or blocked this turn"
    (Lurker: ``conditional``), "Lands on the battlefield and land cards in
    graveyards can't be the targets of spells or abilities your opponents
    control" (Tomik, Distinguished Advokist: ``lands``, the cards in graveyards
    no permanent it shields). ``None`` for a subject or a source this grammar
    doesn't read ("spells that can target only Walls" — Wall of Shadows)."""
    verb = _SHIELD_VERB_RX.search(text)
    if verb is None:
        return None
    lead = _CARDS_IN_A_ZONE_RX.sub("", text[: verb.start()].rstrip())
    head = [comb.norm_word(w) or w for w in lead.split()]
    for at, w in enumerate(head):
        if w in ("gets", "get", "has", "have") and at > 0 and head[-1] == "and":
            head = head[:at]
            break
    subject = _SHIELD_SUBJECTS.get(tuple(head))
    if subject is None:
        return None
    clause = text[verb.end() :].split(".", 1)[0]
    words = [comb.norm_word(w) for w in clause.split()]
    conditional = "unless" in words
    if conditional:
        words = words[: words.index("unless")]
    items: list[list[str]] = [[]]
    for w in words:
        if (
            w == "or"
            and items[-1]
            and items[-1][-1] in ("spells", "control", "sources")
        ):
            items.append([])
        elif w == "of" and not items[-1]:
            continue
        else:
            items[-1].append(w)
    spells = abilities = False
    spell_quality = source_quality = ""
    reads = [_shield_item(item) for item in items]
    if any(read is None for read in reads):
        return None
    # "spells or abilities your opponents control" (CR 702.11b's own words): the
    # closing "your opponents control" qualifies every bare item before it
    bare_lead = all(item[-1] in ("spells", "abilities") for item in items[:-1])
    opponents = all(read[2] for read in reads if read) or (
        bare_lead and bool(reads[-1] and reads[-1][2])
    )
    for read in reads:
        assert read is not None
        kind, quality, _theirs = read
        if kind == "spells":
            spells, spell_quality = True, quality
        else:
            abilities, source_quality = True, quality
    return TargetingShield(
        subject=subject[0],
        attachment=subject[1],
        spells=spells,
        abilities=abilities,
        spell_quality=spell_quality,
        source_quality=source_quality,
        opponents=opponents,
        conditional=conditional,
    )


# ── What a targeting payoff watches target ─────────────────────────────────────

#: A targeting payoff's event: "[subject] becomes the target of …" / "become
#: the target of …", or "[player] cast(s) / activate(s) … that targets …".
_TARGETED_BY_RX = re.compile(
    r"(?P<watched>[^,.]*?)\bbecomes? the target of (?P<of>[^,.]*)"
    r"|(?P<caster>\b(?:you|an opponent|a player|each player)) "
    r"(?P<verb>cast|casts|activate|activates) (?P<what>[^,.]*?) that targets "
    r"(?P<target>[^,.]*)",
    re.IGNORECASE,
)
#: Words naming your own object as a target or the watched object: "a creature
#: you control", the card itself ("~", "it", "this creature"), "you".
_YOURS_RX = re.compile(r"\byou control\b|~|\bit\b|\bthis \w+|^\s*you\b", re.IGNORECASE)
_THEIRS_RX = re.compile(
    r"\b(?:an opponent controls|your opponents control|an opponent)\b", re.IGNORECASE
)


@dataclass(frozen=True)
class TargetingPayoff:
    """A targeting payoff a parked clause states (CR 115.1: a spell or an
    ability targets as it is put on the stack): what does the targeting
    (``source``: ``"spell"``, ``"ability"`` or ``""`` for "a spell or ability")
    and whose targeting it rewards (``side``: ``"you"`` — your spell or ability
    targets your own object; ``"opponents"`` — an opponent's does, or the
    target is an opponent's; ``"any"`` — either)."""

    source: str
    side: str


def _kind_of(words: set[str]) -> str | None:
    spell = bool(words & {"spell", "spells"})
    ability = bool(words & {"ability", "abilities"})
    if spell and ability:
        return ""
    return "spell" if spell else "ability" if ability else None


def targeting_payoffs(text: str, *, quoted: bool = True) -> frozenset[TargetingPayoff]:
    """The targeting payoffs a parked clause states: "Whenever you become the
    target of a spell" (Dormant Gomazoa: a spell, anyone's), "Whenever you cast
    a spell that targets a creature you control" (Iron Fist, Living Weapon:
    your spell on your creature), "Whenever ~ becomes the target of an ability
    that targets only it" (Agrus Kos, Eternal Soldier: an ability, anyone's),
    "Whenever you activate an ability that targets only ~" (Bill Potts: your
    ability on the card), "… enchanted creature becomes the target of an Aura
    spell" (Brine Comber's back face). Without ``quoted`` a quoted ability's
    words are left out: a payoff the clause hands another object ("It
    perpetually gains 'Whenever ~ becomes the target of a spell or ability, draw
    a card'" — Niambi, Beloved Protector) is not the clause's own. Empty when it
    states none."""
    out: set[TargetingPayoff] = set()
    for m in _TARGETED_BY_RX.finditer(text if quoted else _unquoted(text)):
        if m.group("verb"):
            source = (
                "spell" if m.group("verb").lower().startswith("cast") else "ability"
            )
            caster = m.group("caster").lower()
            target = m.group("target")
            if caster == "an opponent" or _THEIRS_RX.search(target):
                side = "opponents"
            elif caster == "you" and _YOURS_RX.search(target):
                side = "you"
            else:
                side = "any"
            out.add(TargetingPayoff(source, side))
            continue
        of = m.group("of")
        kind = _kind_of({comb.norm_word(w) for w in of.split()[:6]})
        if kind is None:
            continue
        watched = m.group("watched").split(" or ")[-1]
        if _THEIRS_RX.search(of) or _THEIRS_RX.search(watched):
            side = "opponents"
        elif re.search(r"\byou control\b", of) and _YOURS_RX.search(watched):
            side = "you"
        else:
            side = "any"
        out.add(TargetingPayoff(kind, side))
    return frozenset(out)


# ── A creature chosen for a one-off effect ─────────────────────────────────────


@dataclass(frozen=True)
class ChosenCreature:
    """A creature a parked "choose a creature …" instruction picks: whose it is
    (phase's ``controller``: ``"Opponent"`` / ``"You"`` / ``None``) and the
    extreme it must hold among them ("with the least toughness": ``("Min",
    "Toughness")``; ``None`` for none)."""

    controller: str | None
    extreme: tuple[str, str] | None


_CHOSEN_CREATURE = comb.seq(
    comb.phrase({"choose"}, {"a"}, {"creature"}),
    comb.opt(
        comb.seq(
            comb.phrase({"with"}, {"the"}),
            comb.alt(
                comb.value("Min", comb.keyword({"least"})),
                comb.value("Max", comb.keyword({"greatest"})),
            ),
            comb.alt(
                comb.value("Toughness", comb.keyword({"toughness"})),
                comb.value("Power", comb.keyword({"power"})),
            ),
            comb.phrase({"among"}, {"creatures"}),
        )
    ),
    comb.alt(
        comb.value("Opponent", comb.phrase({"your"}, {"opponents"}, {"control"})),
        comb.value("Opponent", comb.phrase({"an"}, {"opponent"}, {"controls"})),
        comb.value("You", comb.phrase({"you"}, {"control"})),
    ),
)


def chosen_creature(text: str) -> ChosenCreature | None:
    """The creature a parked instruction chooses, and nothing more: "choose a
    creature with the least toughness among creatures your opponents control"
    (Penregon Besieged). ``None`` for anything else."""
    read = _CHOSEN_CREATURE.run(text)
    if read is None or read[1].strip(" ."):
        return None
    _choose, extreme, controller = read[0]
    return ChosenCreature(
        controller=controller,
        extreme=(extreme[1], extreme[2]) if extreme else None,
    )


# ── "Destroy the rest" after a choice ──────────────────────────────────────────

#: The card type a "choose a …" names, in phase's spelling.
_CHOSEN_TYPES: dict[str, str] = {
    "creature": "Creature",
    "artifact": "Artifact",
    "enchantment": "Enchantment",
    "land": "Land",
    "planeswalker": "Planeswalker",
    "permanent": "Permanent",
}

_REST_DESTROYED = comb.seq(
    comb.opt(comb.phrase({"each"}, {"player"})),
    comb.keyword({"choose", "chooses"}),
    comb.keyword({"a", "an"}),
    comb.keyword(_CHOSEN_TYPES),
    comb.take_until("destroy the rest"),
    comb.tag("destroy the rest"),
)


def rest_destroyed(text: str) -> str | None:
    """The card type of the permanents an ability chooses before destroying
    every other one, where its description is that and nothing more: "Each
    player chooses a creature they control. Destroy the rest." (Divine
    Reckoning); "Choose a creature at random, then destroy the rest." (Last
    One Standing). ``None`` for anything else ("destroy those lands" names
    the chosen ones)."""
    read = _REST_DESTROYED.run(text.strip())
    if read is None or read[1].strip(" ."):
        return None
    return _CHOSEN_TYPES[read[0][3]]


# ── A player named by a phrase phase could not classify ────────────────────────

_PLAYER_PHRASE = comb.alt(
    comb.phrase({"the"}, {"controller", "owner"}, {"of"}),
    comb.phrase({"the"}, {"opponent", "player"}),
)


def names_a_player(phrase: str) -> bool:
    """Whether a target phrase phase could not classify (its ``TargetFallback``
    warning's text) names a player: "the controller of the last red instant
    or sorcery spell that dealt damage to you this turn" (Suffocation); "the
    opponent with the highest life total among your opponents"."""
    return _PLAYER_PHRASE.run(phrase.strip()) is not None


# ── A choice of one land of each basic land type ──────────────────────────────

_BASIC_TYPE_CHOICE = comb.seq(
    comb.keyword({"choose"}),
    comb.keyword({"a", "an"}),
    comb.keyword(_CHOSEN_TYPES),
    comb.phrase({"of"}, {"each"}, {"basic"}, {"land"}, {"type"}),
)


def basic_type_choice(text: str) -> str | None:
    """The card type of what a parked instruction chooses one of for each
    basic land type (CR 205.3i), where it says that and nothing more: "choose
    a land of each basic land type" (Sundering Titan). ``None`` for anything
    else."""
    read = _BASIC_TYPE_CHOICE.run(text.strip())
    if read is None or read[1].strip(" ."):
        return None
    return _CHOSEN_TYPES[read[0][2]]


# ── A trigger on the enchanted permanent ───────────────────────────────────────

_ENCHANTED_EVENT = comb.seq(
    comb.keyword({"when", "whenever"}),
    comb.keyword({"enchanted"}),
    comb.keyword(_CHOSEN_TYPES),
)


def enchanted_trigger_type(text: str) -> str | None:
    """The card type of the enchanted permanent a trigger opens on: "When
    enchanted land becomes tapped, destroy it." (Uncontrolled Infestation)
    names a land, "When enchanted creature dies, …" (Decomposition) a
    creature. ``None`` for a trigger opening on anything else."""
    read = _ENCHANTED_EVENT.run(text.strip())
    return None if read is None else _CHOSEN_TYPES[read[0][2]]


# ── A draw trigger's card ──────────────────────────────────────────────────────

_DRAWN_CARD = comb.seq(
    comb.phrase({"whenever"}, {"you"}, {"draw"}, {"a", "an"}),
    _SUBTYPE,
    comb.keyword({"card"}),
)


def drawn_card_subtype(text: str) -> str | None:
    """The subtype of the card a draw trigger watches you draw, and nothing
    more: "Whenever you draw a Dragon card" (Darigaaz's Whelp). ``None`` for
    anything else."""
    read = _DRAWN_CARD.run(text)
    if read is None or read[1].strip():
        return None
    return read[0][1]


# ── An enters-tapped clause on the starting player ─────────────────────────────

_STARTING_PLAYER = comb.phrase({"you"}, {"were"}, {"the"}, {"starting"}, {"player"})
_SELF_ENTERS_TAPPED = comb.seq(
    comb.preceded(comb.ws(), comb.tag("~")), comb.phrase({"enters"}, {"tapped"})
)
_STARTING_PLAYER_TAPPED = comb.seq(
    comb.opt(
        comb.seq(
            comb.phrase({"during"}, {"your"}, {"first"}),
            comb.take_until(",", within="."),
            comb.tag(","),
        )
    ),
    comb.alt(
        comb.seq(comb.keyword({"if"}), _STARTING_PLAYER, _SELF_ENTERS_TAPPED),
        comb.seq(_SELF_ENTERS_TAPPED, comb.keyword({"if"}), _STARTING_PLAYER),
    ),
)


def starting_player_tapped(text: str) -> bool:
    """Whether a replacement's description has the card enter tapped only if
    its controller was the starting player (CR 103.1), and says nothing more:
    "If you were the starting player, ~ enters tapped." (Desert Cenote);
    "During your first three turns of the game, ~ enters tapped if you were the
    starting player." (Captivating Crossroads)."""
    read = _STARTING_PLAYER_TAPPED.run(text)
    return read is not None and not read[1].strip(" .")


def trigger_condition_end(sentence: str) -> int:
    """Where a sentence's leading trigger condition ("When ~ is turned face up,",
    "Whenever ~ deals combat damage to a player,") ends, so what follows is the
    effect alone; ``0`` when it opens on none."""
    read = _TRIGGER_PREFIX.run(sentence)
    return len(sentence) - len(read[1]) if read is not None else 0


#: A clause's own trigger event at its head: "When …,", "Whenever …,", "At
#: …," (not an "if" or an "as").
_EVENT_HEAD = _head(frozenset({"when", "whenever", "at"}))


def opens_on_an_event(clause: str) -> bool:
    """Whether a clause opens on a trigger event of its own, so what follows
    happens only as that event does (CR 603.12, a reflexive trigger: "When
    [something happens] this way"; or a trigger written inside another
    ability): "When this ability resolves for the third time this turn, ~
    fights up to one target creature you don't control" (Gimli, Mournful
    Avenger); "Whenever you reveal a nonland card this way, ~ deals 3 damage
    to any target" (Keranos, God of Storms)."""
    return _EVENT_HEAD.run(clause.strip()) is not None


_TOP_CARDS_RX = re.compile(r"\bthe top (?:\w+ )?cards?\b(?! of)", re.IGNORECASE)
_YOUR_LIBRARY_RX = re.compile(r"\byour library\b", re.IGNORECASE)


def with_elided_library(lead: str, instruction: str) -> str:
    """``instruction`` with the library its "the top X cards" elides, where the
    instructions before it (``lead``) name only your library: "Shuffle your
    library, then exile the top X cards" (Magus of the Mind) exiles the top of
    your library. ``instruction`` itself otherwise."""
    if not _TOP_CARDS_RX.search(instruction) or "library" in instruction.lower():
        return instruction
    if not _YOUR_LIBRARY_RX.search(lead):
        return instruction
    return _TOP_CARDS_RX.sub(lambda m: f"{m.group(0)} of your library", instruction, 1)


_CHOOSE_A_RX = re.compile(r"^choose (?:a|an|one)\b(?P<rest>[^.]*)", re.IGNORECASE)


def opens_with_choice(description: str) -> bool:
    """Whether an ability's clause, its lead (a trigger, a cost, a duration)
    peeled, opens on a "choose a …" that names no target: "Choose a Giant
    creature you control" (Crush Underfoot), "Whenever ~ deals combat damage to
    a player, choose an artifact, creature, or land you control"
    (Clambassadors). Not "choose target …", nor "choose one —" (a mode)."""
    peeled = _CLAUSE_LEAD.run(description)
    clause = (peeled[1] if peeled is not None else description).strip()
    m = _CHOOSE_A_RX.match(clause)
    return (
        m is not None
        and not m.group("rest").lstrip().startswith("—")
        and "target" not in m.group("rest").lower()
    )


#: A choice instruction ("choose", "chooses"), read word by word.
_CHOOSE_WORDS = frozenset({"choose", "chooses"})
_TARGET_WORDS = frozenset({"target", "targets"})
#: The words a modal heading counts its modes with (CR 700.2: "instructions for
#: a player to choose a number of those options, such as 'Choose one —'"):
#: "Choose one —", "Choose one or more —", "Choose one or both —", "Choose
#: three.", "Choose up to two —", "Choose X —".
_MODE_COUNT_WORDS = frozenset(
    {
        "one",
        "two",
        "three",
        "four",
        "five",
        "x",
        "or",
        "more",
        "both",
        "up",
        "to",
        "any",
        "number",
        "of",
    }
)


def _modal_heading(raw_after: list[str]) -> bool:
    """Whether the words after a "choose" are a modal heading's count: count
    words only (:data:`_MODE_COUNT_WORDS`), up to a dash, a stop or a colon (or
    the end), with at least one of them."""
    count = 0
    for raw in raw_after:
        if raw.startswith(("—", "-")):
            return count > 0
        word = comb.norm_word(raw)
        if word not in _MODE_COUNT_WORDS:
            return False
        count += 1
        if raw.endswith((".", ":", "—")):
            return True
    return count > 0


def chooses_without_target(description: str) -> bool:
    """Whether an ability's text, quoted abilities left out, states a choice
    ("choose", "chooses") that isn't a modal heading ("Choose one —", "Choose
    one or more —", "Choose three." — CR 700.2) and names no target anywhere:
    "Choose five permanents you control" (Clarion Ultimatum), "Choose up to X
    creatures and/or planeswalkers you control" (Temporal Firestorm),
    "Proliferate, then choose any number of permanents you control" (Ripples of
    Potential), "each defending player chooses any number of creatures they
    control" (Camouflage). CR 115.10a: "Just because an object or player is
    being affected by a spell or ability doesn't make that object or player a
    target of that spell or ability. Unless that object or player is
    identified by the word 'target' in the text of that spell or ability, or
    the rule for that keyword ability, it's not a target." So nothing such an
    ability selects by a choice is a target; a keyword whose rule targets
    (earthbend, CR 701.66a: "Target land you control becomes …") makes no
    choice this reads. "Target" is tested over the whole ability, not per
    sentence: "Choose two target creatures … Their controller chooses and
    sacrifices one of them" (Barrin's Spite) holds a target choice the next
    sentence's "chooses" refers back to."""
    raw = _unquoted(description).split()
    words = [comb.norm_word(w) for w in raw]
    if _TARGET_WORDS & set(words):
        return False
    return any(
        w in _CHOOSE_WORDS and not _modal_heading(raw[i + 1 : i + 6])
        for i, w in enumerate(words)
    )


# ── An instruction on one object named without "target" ────────────────────────

#: The instruction each single-object effect is written with, when its object is
#: an indefinite one a player controls ("a creature you control", "a creature
#: they control"), never "target …": phase's effect tag → the phrase.
_UNTARGETED_OBJECT_RXS: dict[str, re.Pattern[str]] = {
    "CopyTokenOf": re.compile(
        r"\ba copy of (?:a|an|another) (?!target\b)[^.,;]*?\byou control\b",
        re.IGNORECASE,
    ),
    "Transform": re.compile(
        r"\btransform (?:a|an|another) (?!target\b)[^.,;]*?\byou control\b",
        re.IGNORECASE,
    ),
    "TurnFaceUp": re.compile(
        r"\bturn (?:a|an) (?!target\b)[^.,;]*?\byou control face up\b", re.IGNORECASE
    ),
    "TargetOnly": re.compile(
        r"\bchooses? (?:a|an) (?!target\b)[^.,;]*?\b(?:you|they) controls?\b",
        re.IGNORECASE,
    ),
}
#: The same instruction aimed at a target ("a copy of target creature", "turn
#: target creature face up"): with one beside it, which effect is the
#: untargeted one is no longer the structure's to tell.
_TARGETED_OBJECT_RXS: dict[str, re.Pattern[str]] = {
    "CopyTokenOf": re.compile(r"\bcopy of (?:up to \w+ )?target\b", re.IGNORECASE),
    "Transform": re.compile(r"\btransform (?:up to \w+ )?target\b", re.IGNORECASE),
    "TurnFaceUp": re.compile(r"\bturn (?:up to \w+ )?target\b", re.IGNORECASE),
    "TargetOnly": re.compile(r"\bchooses? (?:\w+ |up to \w+ )?target\b", re.IGNORECASE),
}


def untargeted_object_effects(description: str) -> frozenset[str]:
    """The single-object effects (phase's tags) an ability's text, quoted
    abilities left out, writes ONCE and only on an indefinite object a player
    controls, never on a target: "Create a token that's a copy of a permanent
    you control" (Awaken the Maelstrom: ``CopyTokenOf``), "transform an
    Incubator token you control" (Sunder the Gateway: ``Transform``), "You may
    turn a creature you control face up" (Bustle: ``TurnFaceUp``), "That player
    … may choose a creature they control" (Flaming Gambit: ``TargetOnly``,
    beside its real "target player"; the creature is that player's). Such an
    object is chosen as the effect resolves, never targeted (CR 115.10a: only
    "target" makes an object a target). A tag the text also writes on a target
    is left out: which effect is which is then a guess."""
    text = _unquoted(description)

    def untargeted(rx: re.Pattern[str]) -> list[str]:
        # a phrase whose object says "target" anywhere is a target's ("Choose a
        # counter on target enchantment you control" — Dathon, His Heart Open)
        return [
            m.group(0)
            for m in rx.finditer(text)
            if not _TARGET_WORDS & {comb.norm_word(w) for w in m.group(0).split()}
        ]

    return frozenset(
        tag
        for tag, rx in _UNTARGETED_OBJECT_RXS.items()
        if len(untargeted(rx)) == 1 and not _TARGETED_OBJECT_RXS[tag].search(text)
    )


_ANY_NUMBER_OF_OPPONENTS = comb.phrase(
    {"for"}, {"any"}, {"number"}, {"of"}, {"opponents"}
)


def per_opponent_head(text: str) -> bool:
    """Whether a parked clause head is "For any number of opponents" and
    nothing more (Windgrace's Judgment: "For any number of opponents, destroy
    target nonland permanent that player controls")."""
    read = _ANY_NUMBER_OF_OPPONENTS.run(text)
    return read is not None and not read[1].strip(" ,.")


# ── A population an effect phase types as one object ───────────────────────────

#: "each" / "all" opening a population of objects, never one of players ("each
#: opponent", "each other player"): the mark is for a group of objects.
_OBJECT_POPULATION = r"(?:each|all) (?!(?:other )?(?:players?|opponents?)\b)"

#: The instruction each effect is written with over a whole population ("each",
#: "all"), never a target: phase's effect tag → the phrase. "Each" / "all" opens
#: the effect's object ("regenerate each …", "on each …") or, for a phase-out,
#: its subject — the run before "phase(s) out", from a sentence, comma, "and" or
#: "then" boundary, with no sentence, comma or "then" inside ("At the beginning
#: of each upkeep, enchanted creature phases out" names no population; "All
#: permanents other than ~ and the chosen permanents phase out" does).
_POPULATION_RXS: dict[str, re.Pattern[str]] = {
    "Regenerate": re.compile(
        rf"\bregenerate {_OBJECT_POPULATION}[^.;]*", re.IGNORECASE
    ),
    "PhaseOut": re.compile(
        rf"(?:^|[.;,:]\s*|\b(?:and|then)\s+){_OBJECT_POPULATION}"
        r"(?:(?!\bthen\b)[^.;,:])*?\bphases? out\b",
        re.IGNORECASE,
    ),
    "PutChosenCounter": re.compile(
        rf"\bput (?:a|one) counter of (?:that|the chosen) kind on {_OBJECT_POPULATION}"
        r"[^.;]*",
        re.IGNORECASE,
    ),
}


#: "… controller sacrifices it", "The player sacrifices that creature", "Its
#: controller may sacrifice it": another party sacrifices the object named.
_CONTROLLER_SACRIFICES_RX = re.compile(
    r"\b(?:controller|player)\s+(?:may\s+)?sacrifices?\s+"
    r"(?:it|them|that\s+\w+|those\s+\w+)\b",
    re.IGNORECASE,
)
#: "sacrifice ~", "sacrifice this creature": the card itself.
_SACRIFICE_THE_CARD_RX = re.compile(
    r"\bsacrifice\s+(?:~|this\s+(?:creature|artifact|enchantment|permanent|land)\b)",
    re.IGNORECASE,
)


#: "sacrifice it", "sacrifice that creature": you are told to sacrifice the
#: object named. Beside a "sacrifice this creature" (Phantasmal Mount has
#: both) the one typed node can't be told from the text.
_SACRIFICE_AN_IT_RX = re.compile(
    r"\bsacrifice\s+(?:it|them|that\s+\w+|those\s+\w+)\b", re.IGNORECASE
)


def sacrificed_it_reading(description: str) -> str:
    """What an ability's text, quoted abilities left out, says of the one
    sacrifice phase types on an "it" (``Sacrifice{target: ParentTarget}``),
    where the node cannot: ``"controller"`` when the object's controller is
    told to sacrifice it ("Target artifact creature's controller sacrifices
    it" — Arcum Dagsson; "The player sacrifices that creature" — Ashling, the
    Extinguisher), ``"card"`` when the text names the card and phase bound the
    sacrifice to the ability's target ("When that creature leaves the
    battlefield this turn, sacrifice this creature" — Heart Wolf), else ``""``:
    you are told to sacrifice it ("Sacrifice it at the beginning of the next
    end step" — Slave of Bolas), which does nothing to a permanent you don't
    control (CR 701.21a)."""
    text = _unquoted(description)
    cost, colon, body = text.partition(": ")
    if colon and "." not in cost:
        text = body  # "Sacrifice this creature:" is a cost, read elsewhere
    if _CONTROLLER_SACRIFICES_RX.search(text):
        return "controller"
    if _SACRIFICE_THE_CARD_RX.search(text) and not _SACRIFICE_AN_IT_RX.search(text):
        return "card"
    return ""


def population_effects(description: str) -> frozenset[str]:
    """The effects (phase's tags) an ability's text, quoted abilities left out,
    writes over a whole population and never on a target: "Regenerate each
    creature you control" (Wrap in Vigor: ``Regenerate``), "All permanents you
    control phase out" (Teferi's Protection: ``PhaseOut``), "Put a counter of
    that kind on each other creature you control" (Contractual Safeguard:
    ``PutChosenCounter``). A population "each" or "all" names is no target (CR
    115.10a: only "target" makes an object one). A tag whose phrase holds
    "target", or that the text writes twice, is left out."""
    text = _unquoted(description)
    out: set[str] = set()
    for tag, rx in _POPULATION_RXS.items():
        found = [m.group(0) for m in rx.finditer(text)]
        if len(found) == 1 and not _TARGET_WORDS & {
            comb.norm_word(w) for w in found[0].split()
        }:
            out.add(tag)
    return frozenset(out)


# ── Limits an ability's text states (the recovery stage's ``mark_unread``) ────
# A condition or a restriction on what an instruction takes is a limit the
# impact number has to read before it counts an ability every turn. phase types
# most of them; these phrases name the ones the recovery stage checks the
# typed ability for, and marks where no node of it carries one
# (``ConceptNode.unread``). Each kind's phrase only finds the words; whether
# the structure carries the limit is the recovery stage's structural test.

#: A condition on whether the instruction happens: "if", "unless", "as long
#: as", "only if"; a player the ability may choose only under a condition
#: ("target opponent who has at least two fewer creature cards in their
#: graveyard" — Keeper of the Dead). "If you do", "if able" and a replacement's
#: "would … instead" (CR 614.1a) are no such condition.
_STATED_CONDITION_RX = re.compile(
    r"\b(?:if|unless|(?<!for )as long as)\b"
    r"(?!\s+(?:you do|able|a player does|they do)\b)"
    r"|\btarget (?:opponent|player) who\b"
    # a reflexive trigger on a number reached ("When its power becomes 20 this
    # way, it deals 20 damage to any target" — Inferno of the Star Mounts)
    r"|\bwhen [^,.;]*\bbecomes \d+\b",
    re.IGNORECASE,
)
#: A player chosen only under a condition, whose permanents a later sentence
#: names ("Choose target opponent who has at least two fewer creature cards in
#: their graveyard … Destroy target nonblack creature that player controls" —
#: Keeper of the Dead): the condition governs the whole ability.
_CONDITIONED_PLAYER_RX = re.compile(
    r"\btarget (?:opponent|player) who\b", re.IGNORECASE
)
#: A replacement's sentence ("If a nontoken creature would die, exile it
#: instead"; "exile it instead of putting it into your graveyard"): CR
#: 614.1a, an effect that uses "instead", modifies an event and is no
#: condition on an instruction.
_REPLACEMENT_SENTENCE_RX = re.compile(
    r"\b(?:if|when)\b[^,.;]*\bwould\b[^.]*\.?|\bwould\b[^.]*\binstead\b[^.]*"
    r"|\binstead of\b[^.]*"
    # a casting restriction ("Cast this spell only if you were dealt damage
    # this turn …" — Suffocation), which phase carries on the card's root
    r"|\bcast this spell only\b[^.]*\.?",
    re.IGNORECASE,
)
#: The creatures in combat with the card: "target creature it's blocking"
#: (Goblin Snowman), "blocked by this creature", "blocking or blocked by ~".
_COMBAT_RELATION_RX = re.compile(
    r"(?<!\w)(?:it's|it is|~ is) blocking\b"
    r"|\b(?:blocking|blocked by|blocking or blocked by)\s+(?:~|(?:it|this creature)\b)"
    r"|\bblocked by target\b"
    r"|\bthat dealt damage to (?:~|(?:it|this creature)\b)",
    re.IGNORECASE,
)
#: A combat state of what the instruction takes: "each creature that blocked
#: or was blocked this turn" (Heat Stroke).
_COMBAT_STATE_RX = re.compile(
    r"\b(?:that|which) (?:blocked|attacked|is (?:attacking|blocking))\b"
    r"|\b(?:was|were) blocked\b"
    r"|\b(?:attacking|blocking|blocked|unblocked) creatures?\b",
    re.IGNORECASE,
)
#: A quality chosen as the card entered or as the ability resolved ("target
#: permanent of the chosen color" — Pentarch Paladin), or a colour word on
#: the creatures it takes ("red creatures get -1/-1" — Chaos Moon).
_CHOSEN_QUALITY_RX = re.compile(
    r"\bof the chosen (?:color|colors|type|creature type|name)\b"
    r"|\b(?:white|blue|black|red|green) (?:creatures|permanents)\b",
    re.IGNORECASE,
)
_REMINDER_RX = re.compile(r"\([^)]*\)")


#: The instruction verbs a sentence that states a limit can govern, each a
#: family of phase's effects (``recovery.mark_unread`` marks the effects of
#: the families its sentence names): damage, destroy, exile, a return, a
#: sacrifice, a -N/-N, a fight, a put into a library.
_LIMITED_VERBS: dict[str, re.Pattern[str]] = {
    "damage": re.compile(r"\bdamage\b", re.IGNORECASE),
    "destroy": re.compile(r"\bdestroys?\b", re.IGNORECASE),
    "exile": re.compile(r"\bexiles?\b", re.IGNORECASE),
    "return": re.compile(r"\breturns?\b", re.IGNORECASE),
    "sacrifice": re.compile(r"\bsacrifices?\b", re.IGNORECASE),
    "shrink": re.compile(r"\bgets? -|-\d+/-\d+|-X/-X", re.IGNORECASE),
    "fight": re.compile(r"\bfights?\b", re.IGNORECASE),
    "library": re.compile(
        r"\b(?:on (?:top|the bottom) of|into) (?:its|their) owners?'s? librar",
        re.IGNORECASE,
    ),
    # the mana family's ("If that card was all colors, draw a card and create
    # two Treasure tokens" — Jared Carthalion)
    "add": re.compile(r"\badds?\b", re.IGNORECASE),
    "create": re.compile(r"\bcreates?\b", re.IGNORECASE),
}
#: A condition's own clause, up to the first comma ("If that card has the
#: chosen name,") or the end of its sentence.
_CONDITION_CLAUSE_RX = re.compile(
    r"\b(?:if|unless)\b[^,.;]*(?:,|(?=[.;]|$))", re.IGNORECASE
)
#: A use that keeps the card tapped through its next untap step ("~ deals 2
#: damage to any target and doesn't untap during your next untap step" —
#: Reveka, Wizard Savant; CR 502.3: an effect can keep a permanent from
#: untapping).
_UNTAP_LIMIT_RX = re.compile(
    r"\bdoesn't untap during (?:your|its controller's) next untap step\b",
    re.IGNORECASE,
)
_INSTEAD_RX = re.compile(r"\binstead\b", re.IGNORECASE)
_LIMIT_RXS: dict[str, re.Pattern[str]] = {
    "untap": _UNTAP_LIMIT_RX,
    "condition": _STATED_CONDITION_RX,
    "combat relation": _COMBAT_RELATION_RX,
    "combat state": _COMBAT_STATE_RX,
    "chosen quality": _CHOSEN_QUALITY_RX,
}


def stated_limits(description: str) -> dict[str, frozenset[str]]:
    """Each kind of limit an ability's own text states, with the instruction
    verbs (:data:`_LIMITED_VERBS`) of the sentences that state it: quoted
    abilities, reminder text and a replacement's sentence left out, and its
    cost before the colon (and nothing for phase's own text of a keyword
    ability, "CR 702.35a: …", built from the rules). The kinds: ``"untap"``
    (the use keeps the card tapped through its next untap step),
    ``"condition"`` (a duration's "for as long as" is none), ``"combat
    relation"`` (the creatures fighting the card), ``"combat state"``
    (creatures that blocked or attacked), ``"chosen quality"`` (a chosen colour
    or type, or a colour word on what it takes). "Destroy target creature. If
    another creature died this turn, draw a card" (Chain Assassination) states
    a condition on no verb of the families. Words only: the recovery stage
    decides whether the typed ability carries each one."""
    if description.startswith("CR "):
        return {}  # phase's own keyword ability, typed from the rules
    out: dict[str, set[str]] = {}
    for _verbs, limits in sentence_limits(description):
        for kind, verbs in limits.items():
            out.setdefault(kind, set()).update(verbs)
    return {kind: frozenset(verbs) for kind, verbs in out.items() if verbs}


def _verbs_in(text: str) -> frozenset[str]:
    return frozenset(verb for verb, vrx in _LIMITED_VERBS.items() if vrx.search(text))


def sentence_limits(
    description: str,
) -> tuple[tuple[frozenset[str], dict[str, frozenset[str]]], ...]:
    """Each sentence of an ability's text (as :func:`stated_limits` reads it),
    in order: the instruction verbs it holds, and each kind of limit it states
    with the verbs that limit governs. The recovery stage lays the ability's
    instructions over the sentences in order, so a fallback's condition ("If
    that player can't, … then sacrifice Doom Foretold") lands on the
    instruction its own sentence holds, not on the one before it."""
    if description.startswith("CR "):
        return ()  # phase's own keyword ability, typed from the rules
    text = _REMINDER_RX.sub("", _unquoted(description))
    cost, colon, body = text.partition(": ")
    if colon and "." not in cost:
        text = body
    text = _REPLACEMENT_SENTENCE_RX.sub("", text)
    sentences = re.split(r"(?<=[.;])\s+", text)
    if _CONDITIONED_PLAYER_RX.search(text):
        sentences = [text]
    out = []
    for sentence in sentences:
        limits: dict[str, frozenset[str]] = {}
        for kind, rx in _LIMIT_RXS.items():
            if kind == "combat state" and _COMBAT_RELATION_RX.search(sentence):
                continue
            if kind == "condition" and _INSTEAD_RX.search(sentence):
                # "It deals 5 damage instead if that target is white" (Lithomantic
                # Barrage): the condition picks the form, the base instruction
                # happens either way
                continue
            if rx.search(sentence):
                # the verbs the condition governs, not the ones it tests ("If a
                # player is dealt damage this way, they discard a card" —
                # Sonic Shrieker: a discard)
                governed = _verbs_in(_CONDITION_CLAUSE_RX.sub(" ", sentence))
                if governed:
                    limits[kind] = governed
        out.append((_verbs_in(sentence), limits))
    return tuple(out)


#: A replacement that exiles what would die ("If a creature dealt damage by
#: the targeted creature would die this turn, exile that creature instead" —
#: Runesword; CR 614.1a).
_EXILE_INSTEAD_RX = re.compile(
    r"\bwould die\b[^.]*\bexile\b[^.]*\binstead\b",
    re.IGNORECASE,
)
#: A clause naming one player's permanents ("all creatures target player
#: controls").
_ONE_PLAYERS_RX = re.compile(
    r"\btarget (?:player|opponent) controls\b|\bthat player controls\b",
    re.IGNORECASE,
)


def states_exile_instead(description: str) -> bool:
    """Whether an ability's text, quoted abilities left out, sets up a
    replacement that exiles a creature that would die (CR 614.1a: an effect
    that uses "instead" is a replacement effect)."""
    return bool(_EXILE_INSTEAD_RX.search(_unquoted(description)))


def names_the_population(description: str, types: list[str]) -> bool:
    """Whether a clause names the permanents of one of ``types`` ("Separate
    all creatures target player controls into two piles": creatures)."""
    return any(
        re.search(rf"\b{re.escape(word.lower())}s?\b", description, re.IGNORECASE)
        for word in types
        if isinstance(word, str)
    )


def names_one_players(description: str) -> bool:
    """Whether a clause names the permanents of one player ("Separate all
    creatures target player controls into two piles" — Do or Die)."""
    return bool(_ONE_PLAYERS_RX.search(description))


#: Permanents "that player controls", and permanents "you control".
_THAT_PLAYERS_RX = re.compile(r"\bthat player controls\b", re.IGNORECASE)
_YOU_CONTROL_RX = re.compile(r"\byou control\b", re.IGNORECASE)


def names_that_players_not_yours(description: str) -> bool:
    """Whether an ability's text names permanents "that player controls" (the
    player an earlier clause named) and none "you control": "Creatures target
    player controls can't block this turn. ~ deals 1 damage to each white
    and/or blue creature that player controls." (Ember Gale), never "tap all
    lands that player controls and untap all lands you control" (Nature's
    Will)."""
    return bool(_THAT_PLAYERS_RX.search(description)) and not _YOU_CONTROL_RX.search(
        description
    )


#: "… tapped this turn to pay for its abilities": the permanents the card's own
#: costs tapped.
_TAPPED_TO_PAY_RX = re.compile(
    r"\btapped this turn to pay for (?:its|~'s) abilities\b", re.IGNORECASE
)


def tapped_to_pay_for_its_abilities(description: str) -> bool:
    """Whether an ability's text names the permanents tapped this turn to pay
    for the card's own abilities ("When ~ dies, destroy all Merfolk tapped this
    turn to pay for its abilities." — Vodalian War Machine)."""
    return bool(_TAPPED_TO_PAY_RX.search(description))


#: A limit on when or how often an ability can be used, or on what pays for
#: it, in a clause phase left unparsed ("Activate no more times each turn than
#: the number of snow Swamps you control" — Withering Wisps; "Spend only red
#: mana on X" — Crimson Hellkite).
_PARKED_LIMIT_RX = re.compile(
    r"^\s*(?:activate|spend|cast) only\b|\bactivate no more\b"
    r"|\bonly (?:during|if|once|as)\b|\bcan't be activated\b",
    re.IGNORECASE,
)


def parked_limit(description: str) -> bool:
    """Whether a clause phase left unparsed limits when, how often or with what
    its ability is used (:data:`_PARKED_LIMIT_RX`), as against one that only
    words what the typed nodes do ("X can't be 0"; "A creature dealt damage
    this way can't block")."""
    return bool(_PARKED_LIMIT_RX.search(description))


#: "target permanent you both own and control" (Obelisk of Undoing).
_YOUR_OWN_TARGET_RX = re.compile(
    r"\btarget [^.;]*?\byou (?:both own and )?control\b", re.IGNORECASE
)
#: "Each player chooses three nonland permanents they control" (Fall of the
#: First Civilization).
_EACH_CHOOSES_RX = re.compile(
    r"\beach player chooses (a|an|one|two|three|four|five|\d+)\b", re.IGNORECASE
)
_NUMBER_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5}
#: A bare object phrase phase parks after a typed sacrifice ("Each opponent
#: sacrifices an artifact creature and a nonartifact creature of their choice"
#: — Perilous Predicament: "a nonartifact creature of their choice").
_ANOTHER_CREATURE_RX = re.compile(
    r"^\s*(?:an?|another)\s+(?:\w+\s+)?creature\b", re.IGNORECASE
)


def names_your_own_target(description: str) -> bool:
    """Whether an ability's text targets a permanent you control ("Return
    target permanent you both own and control to your hand"). A "where X is
    …" binding is no part of the target ("destroy up to X target artifacts
    without mana abilities, where X is the number of Vampires you control" —
    Midnight Arsonist: the Vampires are yours, the artifacts anyone's)."""
    return any(
        _YOUR_OWN_TARGET_RX.search(WHERE_X_BINDING_RX.split(part, maxsplit=1)[0])
        for part in re.split(r"[.;]", _unquoted(description))
    )


def each_player_keeps(description: str) -> int | None:
    """How many permanents each player chooses to keep where the text has each
    player choose some ("Each player chooses three nonland permanents they
    control. Destroy all other nonland permanents": 3), or ``None``."""
    m = _EACH_CHOOSES_RX.search(_unquoted(description))
    if m is None:
        return None
    word = m.group(1).lower()
    return int(word) if word.isdigit() else _NUMBER_WORDS[word]


def namesakes_in_your_graveyard(description: str, name: str) -> int:
    """How many other copies of the card ``name`` a cost asks from your graveyard ("two
    other cards named Say Its Name from your graveyard"), 0 for any other text."""
    m = re.fullmatch(
        rf"(\w+) other cards? named {re.escape(name.lower())} from your graveyard",
        description.strip().lower(),
    )
    if m is None:
        return 0
    word = m.group(1)
    return int(word) if word.isdigit() else _NUMBER_WORDS.get(word, 0)


def another_creature(description: str) -> bool:
    """Whether a parked clause is a bare "a … creature" object phrase."""
    return bool(_ANOTHER_CREATURE_RX.search(description))


# ── How much damage a parked clause deals ─────────────────────────────────────

_STATED_DAMAGE = comb.preceded(
    comb.find_word({"deal", "deals"}),
    comb.seq2(
        comb.alt(comb.regex_word(re.compile(r"\d+")), comb.keyword(_NUMBER_WORDS)),
        comb.keyword({"damage"}),
    ),
)


def stated_damage(clause: str) -> int | None:
    """The fixed amount of damage a clause phase parks deals, where it states
    one: "~ deals 1 damage to any target" (Karn, Living Legacy's emblem), 1.
    ``None`` where its amount is an X or a count ("deals X damage", "deal
    damage to any target equal to the number of times that spell was
    kicked", "it deals that much damage"; a binding alone, "where X is the
    number of times ~ has mutated")."""
    read = _STATED_DAMAGE.run(clause)
    if read is None:
        return None
    word = comb.norm_word(read[0][0])
    return int(word) if word.isdigit() else _NUMBER_WORDS[word]


# ── Counters a die's results put on a creature ────────────────────────────────

#: A +1/+1 or -1/-1 counter as phase names its kind (CR 122.1a).
_PT_COUNTER_KINDS = {"+1/+1": "P1P1", "-1/-1": "M1M1"}


def die_result_counters(clause: str) -> str | None:
    """The kind of counter (phase's name: ``M1M1``, ``P1P1``) a clause phase
    parks after a roll of dice puts on the creature named before it, for each
    even or each odd result, and nothing more: "For each even result, put two
    -1/-1 counters on that creature" (Attempted Murder), ``M1M1``. ``None``
    for any other clause: counters on another object ("on ~", "on a creature
    of your choice"), another instruction ("create a 1/2 … token"), another
    kind of counter."""
    words = clause.strip().rstrip(".").split()
    norm = [comb.norm_word(w) for w in words]
    if (
        len(words) != 11
        or norm[:2] != ["for", "each"]
        or norm[2] not in ("even", "odd")
        or norm[3:5] != ["result", "put"]
        or norm[5] not in _NUMBER_WORDS
        or norm[7] not in ("counter", "counters")
        or norm[8:] != ["on", "that", "creature"]
    ):
        return None
    return _PT_COUNTER_KINDS.get(words[6])


# ── How many cards a parked discard takes ─────────────────────────────────────

_DISCARDS_A_COUNT = comb.seq(
    comb.keyword({"discard", "discards"}),
    comb.keyword(_NUMBER_WORDS),
    comb.alt(
        comb.keyword({"card", "cards"}),
        comb.phrase({"of"}, {"them"}),
    ),
)


def parked_discard_count(clause: str) -> int | None:
    """How many cards a parked discard clause takes, where the clause is that
    discard and nothing more: "discard a card" 1, "discard one of them" 1
    (Soldevi Sage's "Draw three cards, then discard one of them"), "discard two
    cards" 2. ``None`` for any other clause: a count of no number ("discard the
    rest", "discard your hand", "discard one or more land cards"), and a
    discard with more after it, a condition ("discard a card unless …") or an
    alternative ("discard a card or sacrifice a permanent")."""
    read = _DISCARDS_A_COUNT.run(clause)
    if read is None or read[1].strip(" ."):
        return None
    return _NUMBER_WORDS[read[0][1]]


# ── A parked add of mana ──────────────────────────────────────────────────────


#: A parenthesized span: reminder text, never the instruction ("(… you add
#: {U}{U}{B}.)").
_REMINDER_SPAN_RX = re.compile(r"\([^()]*\)")
#: The subjects a parked add can name, each read whole (:func:`_adder`). Any
#: other ("that player adds {R}", "they add {B}": a player the clause alone
#: cannot place) is no add this reader reads.
_ADDER = comb.alt(
    comb.value("chosen", comb.phrase({"a"}, {"player"}, {"of"}, {"your"}, {"choice"})),
    comb.value("chosen", comb.phrase({"target"}, {"player"})),
    comb.value("each", comb.phrase({"each"}, {"player"})),
    comb.value("opponents", comb.phrase({"each", "an", "target"}, {"opponent"})),
    comb.value("its controller", comb.phrase({"its"}, {"controller"})),
    comb.value("you", comb.keyword({"you"})),
)
#: The words that end the subject's search backwards: a new instruction starts
#: after them ("Then that player loses all unspent mana and you add …").
_SUBJECT_BREAKS = frozenset({"then", "and"})
#: A count in the clause: "for each …", "equal to …", an X, or the mana an
#: earlier instruction made another player lose ("this way").
_COUNTED_ADD = comb.scan(
    comb.alt(
        comb.phrase({"for"}, {"each"}),
        comb.phrase({"equal"}, {"to"}),
        comb.keyword({"x"}),
        comb.phrase({"this"}, {"way"}),
    )
)
#: Where the object of the add ends: a count, a binding, a timing.
_OBJECT_END = comb.alt(
    comb.phrase({"for"}, {"each"}),
    comb.phrase({"equal"}, {"to"}),
    comb.keyword({"where"}),
    comb.phrase({"at"}, {"the"}, {"beginning"}),
)


def _adder(subject: list[str]) -> ManaAdder | None:
    """Who a subject (the words between the add and the instruction's start)
    names: none is the instruction's own (``you``); a "may" before the verb
    is no part of it; ``None`` for a subject :data:`_ADDER` does not read
    whole."""
    words = (
        subject[:-1] if subject and comb.norm_word(subject[-1]) == "may" else subject
    )
    if not words:
        return "you"
    read = _ADDER.run(" ".join(words))
    return None if read is None or read[1].strip() else read[0]


def _names_mana(object_words: list[str]) -> bool:
    """Whether the object of an add names mana: a mana symbol, or the word
    "mana" that is no "mana value" or "mana cost". "Add three to the result"
    and "add a +1/+1 counter for each {G} spent" (its symbol after the count)
    name none."""
    for i, raw in enumerate(object_words):
        if "{" in raw:
            return True
        after = comb.norm_word(object_words[i + 1]) if i + 1 < len(object_words) else ""
        if comb.norm_word(raw) == "mana" and after not in ("value", "cost"):
            return True
    return False


def _symbols(word: str) -> str | None:
    """A word that is mana symbols and nothing else (:data:`_MANA_ONLY_RX`,
    a trailing comma or period aside), else ``None``."""
    bare = word.rstrip(".,")
    return bare if _MANA_ONLY_RX.fullmatch(bare) else None


def _symbols_mana(symbols: str) -> int:
    """The mana a run of symbols adds: its mana value (the cost code's
    ``cost_text.mana_value_of_cost``: a generic symbol its number, any other
    one)."""
    # imported here: the cost code imports the crosswalk reads, which import
    # this module
    from mtg_utils._card_ir.crosswalk.cost_text import mana_value_of_cost

    return mana_value_of_cost(symbols) or 0


def _stated_mana(after: str) -> int | None:
    """The mana the words after "add" state: a run of symbols, one size of
    each alternative ("{U} or {C}{U}": the smaller, as a choice among
    combinations of two sizes; a generic symbol its number), or "<number>
    mana"; ``None`` for any other."""
    sizes: list[int] = []
    rest = after
    while (w := comb.word().run(rest)) is not None and (
        symbols := _symbols(w[0])
    ) is not None:
        sizes.append(_symbols_mana(symbols))
        rest = w[1]
        joined = comb.keyword({"or"}).run(rest)
        if joined is None:
            break
        rest = joined[1]
    if sizes:
        return min(sizes)
    stated = comb.seq(_STATED_NUMBER, comb.keyword({"mana"})).run(after)
    return None if stated is None else stated[0][0]


def _split_at_add(sentence: str) -> tuple[list[str], str] | None:
    """The words before the sentence's first "add"/"adds" back to the
    instruction's start (a comma, a colon or :data:`_SUBJECT_BREAKS`), and the
    text after the verb; ``None`` where the sentence has no add."""
    lead: list[str] = []
    rest = sentence
    while (w := comb.word().run(rest)) is not None:
        raw, rest = w
        if comb.norm_word(raw) in ("add", "adds"):
            return lead, rest
        if raw.endswith((",", ":")) or comb.norm_word(raw) in _SUBJECT_BREAKS:
            lead = []
        else:
            lead.append(raw)
    return None


def _object_words(after: str) -> list[str]:
    """The add's object: the words after the verb up to a clause delimiter or
    :data:`_OBJECT_END`."""
    out: list[str] = []
    rest = after
    while _OBJECT_END.run(rest) is None and (w := comb.word().run(rest)) is not None:
        raw, rest = w
        out.append(raw)
        if raw.endswith((",", ".", ";")):
            break
    return out


#: "one mana of a chosen color" / "of the chosen color", the add's whole object.
_CHOSEN_COLOR = comb.phrase(
    {"one"}, {"mana"}, {"of"}, {"a", "the"}, {"chosen"}, {"color", "color."}
)


def _form(object_words: list[str]) -> ManaForm:
    """The typed form phase writes for an add's whole object
    (:data:`ManaForm`): colorless symbols alone, or one mana of a chosen
    color; ``""`` for any other."""
    if len(object_words) == 1 and (symbols := _symbols(object_words[0])):
        return "colorless" if set(symbols) <= {"{", "}", "C"} else ""
    read = _CHOSEN_COLOR.run(" ".join(object_words))
    return "chosen color" if read is not None and not read[1].strip() else ""


def parked_mana(clause: str) -> ParkedMana | None:
    """A parked clause that adds mana, as :class:`ParkedMana`: an add in the
    clause's first sentence (reminder text aside) whose subject
    :func:`_adder` reads ("Add one mana of any type that land could produce"
    — Benthic Explorers; "For each artifact or creature card in target
    opponent's graveyard, add {C}" — Spoils of Evil; "A player of your choice
    adds {C}" — Victory Chimes; "you add the mana lost this way" — Drain Power)
    and whose object names mana (:func:`_names_mana`). ``None`` for any other
    clause: a subject the clause cannot place ("that player adds {R}"), a
    half-match ("Add three to the result"), an add that replaces another
    ("its controller may add an additional {U}{U} instead" — Snowfall: an
    outcome of another add, CR 614.1a) or recolours one ("would add …")."""
    # a quoted ability's add is that ability's, not the clause's ("… perpetually
    # gains "Whenever ~ is tapped for mana, add an additional {G}."")
    text = _unquoted(_REMINDER_SPAN_RX.sub(" ", _FAILED_PREFIX.sub("", clause))).strip()
    if comb.scan(comb.keyword({"instead", "would"})).run(text) is not None:
        return None
    sentence = re.split(r"\.(?:\s|$)", text, maxsplit=1)[0]
    split = _split_at_add(sentence)
    if split is None:
        return None
    lead, after = split
    who = _adder(lead)
    words = _object_words(after)
    if who is None or not _names_mana(words):
        return None
    if _COUNTED_ADD.run(sentence) is not None:
        return ParkedMana(None, who)
    whole = " ".join(words) == after.strip()
    return ParkedMana(_stated_mana(after), who, _form(words) if whole else "")


#: A count of tokens: "a number of …", "for each …", "equal to …", an X.
_COUNTED_TOKENS = comb.scan(
    comb.alt(
        comb.phrase({"number"}, {"of"}),
        comb.phrase({"for"}, {"each"}),
        comb.phrase({"equal"}, {"to"}),
        comb.keyword({"x"}),
    )
)


def parked_token_count(clause: str) -> ParkedTokens | None:
    """A parked clause that creates tokens itself, as :class:`ParkedTokens`
    (CR 111.2: "The player who creates a token is its owner"). ``None`` where
    no "create" stands outside a quoted ability (a perpetual grant of a
    trigger that creates one: "They perpetually gain 'When you cast this
    spell, create a Treasure token …'" — Racketeer Boss), and where the
    creation replaces another ("instead create that token and a Treasure
    token" — Mr. House, President and CEO: an outcome of another instruction,
    CR 614.1a)."""
    text = _unquoted(_FAILED_PREFIX.sub("", clause)).strip()
    if comb.scan(comb.keyword({"instead"})).run(text) is not None:
        return None
    found = comb.scan(comb.keyword({"create", "creates"})).run(text)
    if found is None:
        return None
    tapped = comb.scan(comb.keyword({"tapped"})).run(found[1]) is not None
    if _COUNTED_TOKENS.run(text) is not None:
        return ParkedTokens(None, tapped)
    stated = _STATED_NUMBER.run(found[1])
    return ParkedTokens(None if stated is None else stated[0], tapped)


# ── A parked discard under an "unless" ────────────────────────────────────────

#: phase's own note, at the end of a clause it parks, of an "unless" it could
#: not attach ("… (unless: you waterbend {2})"): no part of the instruction.
_UNLESS_NOTE_RX = re.compile(r"\s*\(unless:[^)]*\)?\s*$", re.IGNORECASE)
#: The mana a payment names, and nothing after it ("{2}", "{1}{U}").
_MANA_ONLY_RX = re.compile(r"^\s*(?:\{[^{}]+\})+\s*$")

_DISCARD_UNLESS = comb.seq(
    comb.keyword({"discard"}),
    comb.keyword(_NUMBER_WORDS),
    comb.keyword({"card", "cards"}),
    comb.keyword({"unless"}),
)
#: "this spell was cast using teamwork" (an additional cost the keyword
#: names); "her additional cost was paid".
_ADDITIONAL_COST_PAID = comb.alt(
    comb.seq(
        comb.phrase({"this"}, {"spell"}, {"was"}, {"cast"}, {"using"}), comb.word()
    ),
    comb.phrase(
        {"her", "his", "its", "their"}, {"additional"}, {"cost"}, {"was"}, {"paid"}
    ),
)
#: "you waterbend {2}" (its ruling: "'Waterbend [cost]' means 'Pay [cost]
#: ...'"), "you pay {1}".
_YOU_PAY = comb.phrase({"you"}, {"pay", "waterbend"})
#: "that land had a nonbasic land type": a check of an object the ability
#: named before.
_THAT_OBJECT_HAD = comb.seq(comb.keyword({"that"}), comb.word(), comb.keyword({"had"}))

#: What an "unless" escape is (:func:`unless_discard`): ``additional_cost`` an
#: additional cost of the card's paid, ``paid`` mana paid as the ability
#: resolves, ``this_turn`` a state of this turn, ``that_object`` a check of an
#: object the ability named before; ``""`` any other escape.
UnlessEscape = Literal["additional_cost", "paid", "this_turn", "that_object", ""]


@dataclass(frozen=True)
class UnlessDiscard:
    """A discard clause under an "unless" (:func:`unless_discard`)."""

    #: How many cards it discards.
    count: int
    #: What its escape is (:data:`UnlessEscape`).
    escape: UnlessEscape
    #: For ``that_object``, the object's noun ("land"), else ``""``.
    named: str = ""


def _this_turn(escape: str) -> bool:
    """Whether each "or" part of an escape ends on "this turn": "a permanent
    entered the battlefield face down under your control this turn or you
    turned a permanent face up this turn"."""
    parts = re.split(r"\s+or\s+", escape.strip(" ."))
    return all(
        [comb.norm_word(w) for w in part.split()[-2:]] == ["this", "turn"]
        for part in parts
    )


def _escape_kind(escape: str) -> tuple[UnlessEscape, str]:
    """:attr:`UnlessDiscard.escape` and :attr:`UnlessDiscard.named` of an
    "unless" escape's words."""
    read = _ADDITIONAL_COST_PAID.run(escape)
    if read is not None and not read[1].strip(" ."):
        return "additional_cost", ""
    paid = _YOU_PAY.run(escape)
    if paid is not None and _MANA_ONLY_RX.match(paid[1].rstrip(" .")):
        return "paid", ""
    if _this_turn(escape):
        return "this_turn", ""
    named = _THAT_OBJECT_HAD.run(escape)
    if named is not None:
        return "that_object", comb.norm_word(named[0][1])
    return "", ""


def unless_discard(clause: str) -> UnlessDiscard | None:
    """A clause phase parks as a discard of a stated count under an "unless"
    (CR 118.12a: "[Do something] unless [a player does something else]"),
    with what its escape is: "discard a card unless this spell was cast using
    teamwork" (Timeline Inquiry) ``additional_cost``; "discard a card unless
    you waterbend {2}" (Waterbending Lesson) ``paid``; "discard a card unless a
    permanent entered the battlefield face down under your control this turn
    or you turned a permanent face up this turn" (Oblivious Bookworm)
    ``this_turn``; "discard a card unless that land had a nonbasic land type"
    (Wonderscape Sage) ``that_object``. phase's own "(unless: …)" note is set
    aside. ``None`` where the clause is no discard of the controller's own
    ("Target player discards a card unless …") or names no count."""
    read = _DISCARD_UNLESS.run(_UNLESS_NOTE_RX.sub("", clause))
    if read is None:
        return None
    escape, named = _escape_kind(read[1])
    return UnlessDiscard(_NUMBER_WORDS[read[0][1]], escape, named)


#: The payer an "unless" names that is the controller of the object its
#: clause acts on: "its controller", "that creature's controller".
_ITS_CONTROLLER = comb.alt(
    comb.phrase({"its"}, {"controller"}),
    comb.seq(comb.keyword({"that"}), comb.word(), comb.keyword({"controller"})),
)
_UNLESS_BY_ITS_CONTROLLER = comb.preceded(comb.find_word({"unless"}), _ITS_CONTROLLER)


def unless_by_its_controller(clause: str) -> bool:
    """Whether a clause phase parks with an "unless" is an instruction whose
    escape the controller of the object it acts on takes (CR 118.12a: "[Do
    something] unless [a player does something else]" means "[A player may
    do something else]. If [that player doesn't], [do something]."), and
    states no other condition: "destroy target permanent unless its
    controller has ~ deal damage to them equal to his power" (Combustion
    Man). phase's own "(unless: …)" note is set aside."""
    text = _UNLESS_NOTE_RX.sub("", clause)
    return (
        len(_STATED_CONDITION_RX.findall(text)) == 1
        and _UNLESS_BY_ITS_CONTROLLER.run(text) is not None
    )


# ── A parked "repeat this process" ────────────────────────────────────────────

_REPEATS_THE_PROCESS = comb.phrase({"repeat"}, {"this"}, {"process"})


def repeats_the_process(text: str) -> bool:
    """Whether a clause phase parks opens on "repeat this process" (a lead-in
    peeled): it does again what the instructions before it did, so it names
    no object of its own beyond what they made ("You may pay {G}. If you do,
    repeat this process except that opponent can't choose a card already
    chosen for ~. Then put the last chosen card into your hand." — Forgotten
    Lore: the card put is the last one the process chose, chosen whether or
    not the process was repeated)."""
    peeled = _CLAUSE_LEAD.run(text)
    clause = (peeled[1] if peeled is not None else text).strip()
    return _REPEATS_THE_PROCESS.run(clause) is not None


_ROMAN = ("I", "II", "III", "IV", "V", "VI", "VII")
_CHAPTER_LINE_RX = re.compile(r"^((?:[IVX]+)(?:,\s*[IVX]+)*)\s+—\s+(.*)$")
_CHAPTER_DESCRIPTION_RX = re.compile(r"^Chapter (\d+)$")


def saga_chapter_text(description: str, oracle: str) -> str:
    """The text of a Saga chapter whose trigger phase describes only as
    "Chapter N": that chapter's line of the face's printed text (CR 715.2b:
    "{rN}—[Effect]", the chapter's roman numeral before its effect), else
    ``description``."""
    m = _CHAPTER_DESCRIPTION_RX.match(description.strip())
    if m is None or not oracle:
        return description
    n = int(m.group(1))
    numeral = _ROMAN[n - 1] if 0 < n <= len(_ROMAN) else ""
    for line in oracle.splitlines():
        found = _CHAPTER_LINE_RX.match(line.strip())
        if found and numeral in [p.strip() for p in found.group(1).split(",")]:
            return found.group(2)
    return description


# ── A condition on the object a cost sacrificed ───────────────────────────────


@dataclass(frozen=True)
class SacrificedGuard:
    """What a dropped "if the sacrificed X was Y" asks of the object a cost
    sacrificed: its card type (``"Creature"`` / ``"Artifact"`` /
    ``"Permanent"``) and the quality it must have (``("supertype",
    "Legendary")``, ``("property", "Modified")``)."""

    card_type: str
    quality: tuple[str, str]


_SACRIFICED_NOUN = comb.alt(
    comb.value("Creature", comb.keyword({"creature"})),
    comb.value("Artifact", comb.keyword({"artifact"})),
    comb.value("Permanent", comb.keyword({"permanent"})),
)
_SACRIFICED_QUALITY = comb.alt(
    comb.value(("supertype", "Legendary"), comb.keyword({"legendary"})),
    comb.value(("property", "Modified"), comb.keyword({"modified"})),
)
_SACRIFICED_GUARD = comb.alt(
    comb.seq(
        comb.phrase({"the"}, {"sacrificed"}),
        _SACRIFICED_NOUN,
        comb.keyword({"was"}),
        _SACRIFICED_QUALITY,
    ).map(lambda r: SacrificedGuard(card_type=r[1], quality=r[3])),
    comb.seq(
        comb.keyword({"the"}),
        _SACRIFICED_QUALITY,
        _SACRIFICED_NOUN,
        comb.phrase({"was"}, {"sacrificed"}),
    ).map(lambda r: SacrificedGuard(card_type=r[2], quality=r[1])),
)


def sacrificed_guard(text: str) -> SacrificedGuard | None:
    """What a condition phase could not parse asks of the object a cost
    sacrificed, and nothing more: "the sacrificed creature was legendary"
    (Gríma Wormtongue), "the modified creature was sacrificed" (Lethal
    Throwdown). ``None`` for anything else."""
    read = _SACRIFICED_GUARD.run(text)
    return read[0] if read is not None and not read[1].strip(" .") else None


def guard_sentence(description: str, guard: str) -> int | None:
    """The index of the sentence of an ability's ``description`` (after its
    cost, where it opens on one) that opens on "If ``guard``,", or ``None``
    when no sentence does: where the instruction a dropped condition gates
    begins."""
    cost, colon, body = description.partition(": ")
    text = body if colon and "." not in cost else description
    want = f"if {guard.strip().lower()},"
    for i, m in enumerate(_SENTENCE_RX.finditer(text)):
        if m.group(0).strip().lower().startswith(want):
            return i
    return None


# ── An opponent's option to have you create a token ────────────────────────────

_HAVE_YOU_CREATE_RX = re.compile(r"\bopponent may have you create\b", re.IGNORECASE)


def opponent_has_you_create(description: str) -> bool:
    """Whether an ability's ``description`` gives an opponent the option to
    have you create a token: "target opponent may have you create two Lander
    tokens" (Terrapact Intimidator). The token is yours (CR 111.2: "The player
    who creates a token is its owner"), the opponent deciding; "each opponent
    may create a Treasure token" (Tempting Contract), the opponents' own
    tokens, is not this."""
    return _HAVE_YOU_CREATE_RX.search(description) is not None


# ── One spell cast from among the cards exiled ─────────────────────────────────

_CASTS_ONE_FROM_AMONG_RX = re.compile(
    r"\byou may cast an? [^.]*?\bspell from among cards exiled with\b", re.IGNORECASE
)


def casts_one_from_among(description: str) -> bool:
    """Whether an ability lets you cast ONE spell from among the cards exiled
    with the card: "you may cast a Hero or noncreature spell from among cards
    exiled with ~" (Scarlet Witch, Chaotic Avenger), never "cast any number of
    spells from among cards exiled with ~" (Forger's Foundry) nor "cast
    instant and sorcery spells from among them" (Ral, Leyline Prodigy)."""
    return _CASTS_ONE_FROM_AMONG_RX.search(description) is not None


# ── A return to the battlefield under an opponent's control ────────────────────

_RETURN_TO_AN_OPPONENT = comb.scan(
    comb.seq(
        comb.phrase({"return"}, {"it", "him", "her"}, {"to"}, {"the"}, {"battlefield"}),
        comb.opt(comb.keyword({"tapped"})),
        comb.phrase({"under"}, {"an"}, {"opponents"}, {"control"}),
    )
)


def returns_to_an_opponent(description: str) -> bool:
    """Whether a clause returns the object it names to the battlefield under
    an opponent's control: "Exile ~, then return it to the battlefield under
    an opponent's control." (Sol'Kanar the Tainted; Zuko, Conflicted's "return
    him"). The effect states the controller (CR 110.2a: "If an effect
    instructs a player to put an object onto the battlefield, that object
    enters the battlefield under that player's control unless the effect
    states otherwise"); "under its owner's control" and "under your control"
    are not this."""
    return _RETURN_TO_AN_OPPONENT.run(description) is not None


# ── An escape's counters and the trigger linked to them ────────────────────────


@dataclass(frozen=True)
class EscapeTrigger:
    """An "escapes with" clause and the trigger linked to it, read off a clause
    phase parks whole: the +1/+1 counters the card escapes with, the sentence
    saying so, the trigger's sentence and its instruction, as written."""

    counters: int
    escapes_with: str
    trigger: str
    instruction: str


_ESCAPES_WITH = comb.seq(
    comb.preceded(comb.ws(), comb.tag("~")),
    comb.phrase({"escapes"}, {"with"}),
    comb.keyword(_NUMBER_WORDS),
    comb.phrase({"1/1"}, {"counter", "counters"}, {"on"}, {"it"}),
)
_ENTERS_THIS_WAY = comb.phrase({"when"}, {"it"}, {"enters"}, {"this"}, {"way"})


def escape_trigger(text: str) -> EscapeTrigger | None:
    """An escape's +1/+1 counters and the trigger linked to them, where a
    clause says that and nothing before it: "~ escapes with two +1/+1 counters
    on it. When it enters this way, each opponent sacrifices a non-Gorgon
    creature of their choice." (Pharika's Spawn: 2, its instruction "each
    opponent sacrifices a non-Gorgon creature of their choice."). CR
    702.138c: such an ability means "If this permanent escaped, it enters
    with [those counters]", and "may have a triggered ability linked to it
    that triggers 'When it enters this way.'" ``None`` for anything else."""
    head = _ESCAPES_WITH.run(text)
    if head is None:
        return None
    trigger = head[1].strip()
    linked = _ENTERS_THIS_WAY.run(trigger)
    if linked is None or not linked[1].strip():
        return None
    return EscapeTrigger(
        counters=_NUMBER_WORDS[head[0][2]],
        escapes_with=text[: len(text) - len(head[1])].strip(),
        trigger=trigger,
        instruction=linked[1].strip(),
    )


# ── The card exiling itself and returning transformed ──────────────────────────


@dataclass(frozen=True)
class SelfTransform:
    """A clause that exiles the card itself and returns it to the battlefield
    transformed, and the damage the card must have dealt this turn for it to,
    where the clause's condition states that (``None`` where it states none)."""

    dealt: int | None


#: The card itself, as phase writes its name in a description.
_TILDE = comb.preceded(comb.ws(), comb.tag("~"))
#: A number as a clause writes it, a digit or a word, as an ``int``.
_STATED_NUMBER = comb.alt(
    comb.regex_word(re.compile(r"\d+")), comb.keyword(_NUMBER_WORDS)
).map(
    lambda w: (
        int(w) if comb.norm_word(w).isdigit() else _NUMBER_WORDS[comb.norm_word(w)]
    )
)
#: The card itself, as an ability's description names it: "~" or the pronoun
#: the card's own text uses for it.
_THE_CARD = comb.alt(
    comb.keyword({"her", "him"}), comb.seq(_TILDE, comb.opt(comb.tag(",")))
)
#: "[If ~ has dealt N or more damage this turn,] exile her, then return her to
#: the battlefield transformed": the condition, where it heads the exile.
_EXILED_AND_RETURNED_TRANSFORMED = comb.scan(
    comb.seq(
        comb.opt(
            comb.seq(
                comb.keyword({"if"}),
                _TILDE,
                comb.phrase({"has"}, {"dealt"}),
                _STATED_NUMBER,
                comb.phrase({"or"}, {"more"}, {"damage"}, {"this"}, {"turn"}),
            )
        ),
        comb.keyword({"exile"}),
        _THE_CARD,
        comb.phrase({"then"}, {"return"}, {"her", "him"}),
        comb.phrase({"to"}, {"the"}, {"battlefield"}, {"transformed"}),
    )
)


def self_exile_transformed(description: str) -> SelfTransform | None:
    """The card exiling itself and returning to the battlefield transformed,
    where an ability's description says so: "If ~ has dealt 3 or more damage
    this turn, exile her, then return her to the battlefield transformed under
    her owner's control." (Chandra, Fire of Kaladesh: dealt 3). CR 712.11a: a
    double-faced card put onto the battlefield "transformed" enters with its
    back face up; the card is a new object (CR 400.7). The object is the card
    itself ("~", or "her" / "him"), never an "it" that could be a target.
    ``None`` for anything else."""
    read = _EXILED_AND_RETURNED_TRANSFORMED.run(description)
    if read is None:
        return None
    condition = read[0][0]
    return SelfTransform(dealt=None if condition is None else condition[3])


# ── A token copy of each chosen creature ───────────────────────────────────────

_COPY_OF_EACH_CHOSEN = comb.seq(
    comb.phrase({"for"}, {"each"}, {"of"}),
    comb.alt(comb.phrase({"those"}, {"creatures"}), comb.keyword({"them"})),
    comb.phrase(
        {"create"},
        {"a"},
        {"token"},
        {"thats"},
        {"a"},
        {"copy"},
        {"of"},
        {"that"},
        {"creature"},
    ),
)


def copies_each_chosen(clause: str) -> bool:
    """Whether a clause makes one token copy of each creature the ability
    chose, where it says that and nothing before it: "For each of those
    creatures, create a token that's a copy of that creature" (Hate Mirage;
    Twinflame's "For each of them, …"). The tokens are the creating player's
    (CR 111.2: "The player who creates a token is its owner. The token enters
    the battlefield under that player's control"), each with the copiable
    values of the creature it copies (CR 707.2)."""
    return _COPY_OF_EACH_CHOSEN.run(clause) is not None


# ── Tokens created with the card ───────────────────────────────────────────────

_CREATED_WITH_THE_CARD = comb.scan(
    comb.seq(
        comb.phrase({"tokens"}, {"created"}, {"with"}),
        comb.alt(
            comb.keyword({"it"}),
            comb.phrase({"this"}, {"creature", "enchantment", "artifact", "permanent"}),
            _TILDE,
        ),
    )
)


def tokens_created_with_the_card(description: str) -> bool:
    """Whether an ability's description names the tokens created with the
    card itself: "exile any number of tokens created with ~" (Tetravus),
    "exile all other tokens created with this creature" (Faerie Artisans).
    CR 607.2c: an ability that refers to objects "created with [this
    object]" is linked to the card's ability that creates them, and refers
    only to the objects that ability put onto the battlefield."""
    return _CREATED_WITH_THE_CARD.run(description) is not None


# ── A target "you own" ─────────────────────────────────────────────────────────

#: The words that open an object phrase: a target, or a permanent named by
#: what it is ("a nonland permanent you own", "all permanents you own").
_OBJECT_PHRASE_OPENS = frozenset({"target", "a", "an", "another", "all", "each", "any"})
#: The words that end an object phrase before its "you own": another
#: object, a player, a joined clause.
_OBJECT_PHRASE_ENDS = _OBJECT_PHRASE_OPENS | {
    "and",
    "or",
    "you",
    "then",
    "with",
    "from",
    "that",
    "to",
    "of",
    "its",
}
#: "target nontoken creature you own": the words between the phrase's opening
#: word and "you own", none of them ending the object phrase.
_TARGET_YOU_OWN = comb.scan(
    comb.seq(
        comb.keyword(_OBJECT_PHRASE_OPENS),
        comb.many(
            comb.satisfy(lambda w: w not in _OBJECT_PHRASE_ENDS).map(comb.norm_word)
        ),
        comb.phrase({"you"}, {"own"}),
    )
)


def targets_you_own(description: str) -> tuple[frozenset[str], ...]:
    """The words of each object phrase an ability's description names as one
    "you own", one set per phrase: "Exile target nontoken creature you
    own and the top two cards of your library" (Become Anonymous:
    ``({"nontoken", "creature"},)``). A permanent's owner is the owner of the
    card that represents it, its controller by default the player under whose
    control it entered (CR 110.2). Empty where no target is one you own."""
    out: list[frozenset[str]] = []
    rest = _unquoted(description)
    while (read := _TARGET_YOU_OWN.run(rest)) is not None:
        out.append(frozenset(read[0][1]))
        rest = read[1]
    return tuple(out)


# ── Sentences phase parks whole (``_card_ir.parked_sentences``) ───────────────

_INSTEAD_FORM_RXS = (
    re.compile(r"if (?P<guard>.+?), instead (?P<does>.+)"),
    re.compile(r"if (?P<guard>.+?), (?P<does>.+) instead"),
    re.compile(r"(?P<does>.+) instead if (?P<guard>.+)"),
)
_COLOR_NAMES = ("white", "blue", "black", "red", "green")
_ONE_COLOR = "|".join(_COLOR_NAMES)
_MANA_FROM_RX = re.compile(r"mana from an? (\w+) was spent to activate this ability")
_MANA_COLORS_RX = re.compile(
    r"exactly (\w+) colors of mana were spent to activate this ability"
)
_TARGET_COLORS_RX = re.compile(
    rf"that target is ({_ONE_COLOR})(?: and/or ({_ONE_COLOR}))?"
)
_BEHELD_RX = re.compile(
    r"you revealed an? (\w+) card or chose an? \1 as you cast this spell"
)
_COUNTED_TARGET_RX = re.compile(r"that creature has a \+1/\+1 counter on it")
_DAMAGE_RX = re.compile(r"(?:~|it) deals (\d+) damage(?: to it)?")
_POWER_DAMAGE_RX = re.compile(
    r"~ deals damage equal to the power of that card or creature"
)
_DRAW_RX = re.compile(r"draw (\w+) cards?")
_COUNTERS_RX = re.compile(r"put (\w+) \+1/\+1 counters? on (?:~|it)")
_InsteadVerb = Literal["damage", "draw", "counters", "beheld_power"]
_INSTEAD_VERBS: tuple[tuple[_InsteadVerb, re.Pattern[str]], ...] = (
    ("damage", _DAMAGE_RX),
    ("draw", _DRAW_RX),
    ("counters", _COUNTERS_RX),
)


@dataclass(frozen=True)
class ParkedInstead:
    """An "instead" sentence phase parks: the guard it hangs on, as its kind and
    what the kind asks (``("target_colors", "White Blue")``), and the instruction
    that replaces the one before it (``damage`` / ``draw`` / ``counters``) with its
    count."""

    guard: tuple[str, str]
    verb: _InsteadVerb
    count: int


def _count_word(word: str) -> int | None:
    return int(word) if word.isdigit() else _NUMBER_WORDS.get(word)


def _instead_guard(guard: str) -> tuple[str, str] | None:
    if (sacrificed := sacrificed_guard(guard)) is not None:
        named = sacrificed.quality == ("supertype", "Legendary")
        return ("sacrificed", sacrificed.card_type) if named else None
    if found := _MANA_FROM_RX.fullmatch(guard):
        return "mana_from", found[1].capitalize()
    if found := _MANA_COLORS_RX.fullmatch(guard):
        count = _count_word(found[1])
        return ("mana_colors", str(count)) if count else None
    if found := _TARGET_COLORS_RX.fullmatch(guard):
        return "target_colors", " ".join(c.capitalize() for c in found.groups() if c)
    if found := _BEHELD_RX.fullmatch(guard):
        return "beheld", found[1].capitalize()
    if _COUNTED_TARGET_RX.fullmatch(guard):
        return "target_counter", "P1P1"
    return None


def parked_instead(clause: str) -> ParkedInstead | None:
    """An "instead" clause phase parks (CR 614.1a), where both its guard and the
    instruction that replaces the one before it read: "If the sacrificed creature
    was legendary, draw three cards instead" (Nasty End). ``None`` for a guard or an
    instruction not read."""
    text = clause.strip(" .").lower()
    found = next((m for rx in _INSTEAD_FORM_RXS if (m := rx.fullmatch(text))), None)
    guard = _instead_guard(found["guard"]) if found else None
    if found is None or guard is None:
        return None
    for verb, rx in _INSTEAD_VERBS:
        if (read := rx.fullmatch(found["does"])) and (count := _count_word(read[1])):
            return ParkedInstead(guard, verb, count)
    if guard[0] == "beheld" and _POWER_DAMAGE_RX.fullmatch(found["does"]):
        return ParkedInstead(guard, "beheld_power", 0)
    return None


@dataclass(frozen=True)
class TwoArmedStatic:
    """An Aura's line with a "can't attack or block" arm: the creature type its
    other arm asks of the enchanted creature, or ``""`` where the lock's arm is the
    one another player's creature takes."""

    subtype: str


_LOCK_WORDS = "it can't attack or block"
_LOCKED_ELSE_RX = re.compile(
    rf"Enchanted creature .+ as long as it's an? (\w+)\. Otherwise, {_LOCK_WORDS}\.?"
)
_LOCKED_THEIRS_RX = re.compile(
    rf"As long as another player controls enchanted creature, {_LOCK_WORDS}\."
    r" Otherwise, .+"
)


def two_armed_static(description: str) -> TwoArmedStatic | None:
    """Which arm of an Aura's two-armed static locks the enchanted creature (Dog
    Umbra, Bonds of Faith). ``None`` for any other line."""
    if _LOCKED_THEIRS_RX.fullmatch(description):
        return TwoArmedStatic("")
    found = _LOCKED_ELSE_RX.fullmatch(description)
    if found is None or found[1].lower() not in {t.lower() for t in CREATURE_TYPES}:
        return None
    return TwoArmedStatic(found[1])


_LOCK_AND_GRANT_RX = re.compile(
    r"Enchanted creature can't attack or block and has (\".+\")"
)


def lock_beside_a_grant(clause: str) -> str | None:
    """The quoted ability of "Enchanted creature can't attack or block and has
    "..."" (Hold for Ransom), else ``None``."""
    found = _LOCK_AND_GRANT_RX.fullmatch(clause.strip())
    return found[1] if found else None


_CONNIVE_RETURN_RX = re.compile(
    r"When it connives this way, return up to one target (nonland permanent|spell)"
    r" to its owner's hand"
)


def reflexive_return(clause: str) -> str | None:
    """What the reflexive ability of a connive returns to its owner's hand
    (``"nonland permanent"`` / ``"spell"``; CR 603.12), else ``None``."""
    found = _CONNIVE_RETURN_RX.fullmatch(clause.strip(" ."))
    return found[1] if found else None


_PAIR_RX = re.compile(
    r"(?P<life>gain|lose) (?P<n>\d+) life and (?:(?P<incubate>incubate) (?P<x>\d+)"
    r"|(?P<mill>mills?) (?P<cards>\w+) cards?"
    r"|(?P<suspect>suspect) up to one target creature an opponent controls)"
)


def parked_pair(clause: str) -> tuple[int, str, int, bool] | None:
    """Two instructions phase parks as one: life gained, then ``incubate`` or
    ``suspect``; life another player loses, then ``mill``. The life, the second verb,
    its count and whether both are the other player's ("lose 1 life and mills a
    card", the subject cut off: Krydle of Baldur's Gate). ``None`` for any other."""
    found = _PAIR_RX.fullmatch(clause.strip(" ."))
    if found is None or (found["life"] == "lose") != (found["mill"] == "mills"):
        return None
    if found["suspect"]:
        return int(found["n"]), "suspect", 1, False
    if found["incubate"]:
        return int(found["n"]), "incubate", int(found["x"]), False
    count = _count_word(found["cards"])
    return (int(found["n"]), "mill", count, True) if count else None


_MILL_THEN_PUMP_RX = re.compile(
    r"\bmill (\w+) cards?, then (?:~|this creature) gets \+X/\+X"
)


def mill_then(description: str) -> int | None:
    """How many cards an instruction mills before it pumps its own card ("mill two
    cards, then this creature gets +X/+X" — Stubborn Burrowfiend), else ``None``."""
    found = _MILL_THEN_PUMP_RX.search(description)
    return _count_word(found[1]) if found else None


_YOUR_TURN_SIZE_RX = re.compile(
    r"(?:[\w ]+ \u2014 )?During your turn, ~ is an? \w+ with base power and"
    r" toughness (\d+)/(\d+)\."
)
_EQUIPPED_BOOST_RX = re.compile(
    r"^Equipped creature gets \+(\d+)/\+(\d+)\.$", re.MULTILINE
)


def your_turn_size(clause: str) -> tuple[int, int] | None:
    """The base power and toughness a creature has on your turn, where its line also
    gives it a creature type ("Bear Form \u2014 During your turn, ~ is a Bear with base
    power and toughness 4/2" \u2014 Circle of the Moon Druid), else ``None``."""
    found = _YOUR_TURN_SIZE_RX.fullmatch(clause.strip())
    return (int(found[1]), int(found[2])) if found else None


def printed_boost(clause: str, oracle_text: str) -> tuple[int, int] | None:
    """What an Equipment printed "+N/+N" gives where phase took the "+N" for the card's
    short name ("Equipped creature gets ~/~" \u2014 +2 Mace), from its printed line."""
    if not clause.endswith("Equipped creature gets ~/~."):
        return None
    found = _EQUIPPED_BOOST_RX.search(oracle_text)
    return (int(found[1]), int(found[2])) if found else None


@dataclass(frozen=True)
class GuardedInstruction:
    """A trigger's "if <guard>, <instruction>" phase parks whole: the ``guard``'s own
    words where it asks what mana was spent, the ``colors`` of a spell an opponent
    cast this turn where it asks that, and the instruction by its ``verb`` and
    ``count``."""

    guard: str
    colors: tuple[str, ...]
    verb: Literal["spawn", "dig"]
    count: int


_GUARDED_RX = re.compile(
    r"if (?:(?P<mana>\{C\} was spent to cast it)"
    r"|an opponent cast an? (?P<one>\w+) and/or (?P<two>\w+) spell this turn), (?:"
    r"create (?P<spawn>\w+) 0/1 colorless Eldrazi Spawn creature tokens with"
    r' "Sacrifice ~: Add \{C\}\."'
    r"|look at the top (?P<dig>\w+) cards of your library\. You may reveal a permanent"
    r" card from among them and put it into your hand\. Put the rest on the bottom of"
    r" your library in a random order)"
)


def guarded_instruction(clause: str) -> GuardedInstruction | None:
    """What "if {C} was spent to cast it, create two ..." (Drowner of Truth) and "if an
    opponent cast a blue and/or black spell this turn, look at the top four cards ..."
    (Sandstalker Moloch) say; ``None`` for any other: "target opponent may put a
    creature card from their hand onto the battlefield" (Wumpus Aberration) stays
    parked, since the lanes would read it as a put of yours."""
    found = _GUARDED_RX.fullmatch(clause.strip().rstrip("."))
    if found is None:
        return None
    colors = (found["one"].title(), found["two"].title()) if found["one"] else ()
    guard = found["mana"] or ""
    count = _count_word(found["spawn"] or found["dig"])
    verb = "spawn" if found["spawn"] else "dig"
    return GuardedInstruction(guard, colors, verb, count) if count else None


_ON_YOURS_RX = re.compile(r"[Pp]ut (\w+) \+1/\+1 counters? on the creature you control")


def counters_on_the_chosen(clause: str) -> int | None:
    """How many +1/+1 counters go on "the creature you control", the first of a chosen
    pair (Beastie Beatdown), else ``None``."""
    found = _ON_YOURS_RX.fullmatch(clause.strip(" ."))
    if found is None:
        return None
    return 1 if found[1] == "a" else _count_word(found[1])
