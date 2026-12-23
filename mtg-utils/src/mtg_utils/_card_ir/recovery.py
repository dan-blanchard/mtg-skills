"""The ADR-0038 Unimplemented recovery stage.

Re-decorates ``concept == "other"`` :class:`~mtg_utils._card_ir.crosswalk.
ConceptNode`\\ s whose ``.node`` is phase's ``T_effect__Unimplemented`` via the
shared clause grammar (:func:`~mtg_utils._card_ir.clause_grammar.parse_clause`,
falling back to :func:`~mtg_utils._card_ir.clause_grammar.scan_clause`, falling
back to :func:`~mtg_utils._card_ir.clause_grammar.static_token` for a STATIC
idiom phase's own static parser failed on but still parked in a role=effect
Unimplemented node — Staff of the Ages's "Static pattern matched but line
failed static parser: …" diagnostic wrapper), admitting only allowlisted
tokens (:data:`ALLOWLIST`).

Re-decoration keeps the SAME ``.node`` object, so substrate purity (object
identity of phase L1 nodes) holds by construction — this stage only ever
rewrites the overlay's own decoration fields, never the mirror node.

Substrate-wide: wired at the end of ``build_concept_tree``, so signal lanes
AND the compat projection both see recovered readings — ``concept`` for
lanes, the ``category`` override field for compat (``compat._effect_category``
short-circuits on ``cnode.category``).

See ``mtg-utils/GLOSSARY.md`` for the **Recovery stage** / **Re-decoration** /
**Token allowlist** glossary entries.
"""

from __future__ import annotations

import functools
import re
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Literal

from mtg_utils._card_ir._substrate_purity import assert_substrate_pure, l1_identity
from mtg_utils._card_ir.clause_grammar import (
    _SENTENCE_RX,
    _VERB_PRESENT,
    SENTENCE_BREAK_RX,
    WHERE_X_BINDING_RX,
    CardAnaphor,
    CardGroup,
    PumpSubject,
    another_creature,
    binding_sentence,
    class_cost_reduction,
    each_player_keeps,
    gains_prismatic,
    keyword_grants,
    names_one_players,
    names_the_population,
    names_your_own_target,
    namesakes_in_your_graveyard,
    opens_on_an_event,
    parked_discard_count,
    parked_limit,
    parked_mana,
    parked_move_zone,
    parked_perpetual_change,
    parked_token_count,
    parse_clause,
    population_effects,
    replacement_sentences,
    replacement_token,
    sacrificed_it_reading,
    saga_chapter_text,
    scan_clause,
    sentence_limits,
    stated_damage,
    states_exile_instead,
    static_token,
    tokens_created_with_the_card,
    trigger_condition_end,
    unless_by_its_controller,
    with_elided_library,
)
from mtg_utils._card_ir.crosswalk import (
    ARTIFACT_TOKEN_SUBTYPES,
    OTHER,
    AbilityUnit,
    ConceptNode,
    ConceptTree,
    change_zone_dirs,
    counter_keyword,
    counter_kind,
    discard_recipient_scope,
    iter_mod_sites,
    iter_nested_granted_bodies,
    keyword_subject,
    list_field,
    mod_keyword_name,
    parked_prevention,
    residue_is,
    tag_of,
    unit_zones,
    walk_effect_chain,
)
from mtg_utils._card_ir.crosswalk.core import (
    GRANTED_RECOVERY_ATTR,
    NAMESAKES_ATTR,
    UNPARSED_COST_ATTR,
)
from mtg_utils._card_ir.crosswalk.protection import TO_SELF
from mtg_utils._card_ir.crosswalk.reads import (
    PARKED_UNLESS,
    UNLESS_CONDITIONS,
    UNLESS_DECLINED,
    filter_controller,
    iter_cost_leaves,
    parked_unless_discard,
)
from mtg_utils._card_ir.mirror.runtime import TypedMirrorNode
from mtg_utils._card_ir.parked_ledger import mark_parked_lines
from mtg_utils._card_ir.parked_marks import PRISMATIC_RIDER
from mtg_utils._card_ir.perpetual_rules import EARLIER, EVERYWHERE, PERPETUAL_RESIDUES
from mtg_utils._card_ir.text_idioms import _DICE_TRIG


@dataclass(frozen=True)
class TokenRule:
    """One allowlisted grammar token -> the decoration it earns."""

    concept: str  # signal-facing ConceptNode.concept the lanes read
    category: str  # compat-facing old-IR category override
    zones: tuple[str, ...] = ()  # optional zone correction (e.g. reanimate)
    # Decorate the node with the clause's reading (:func:`read_clause`): scope,
    # subject marks, zones. Every row whose lanes test the clause does; the
    # rows that don't keep the overlay's own decoration. ``make_token`` can't:
    # a token node's ``subject`` is the token's own types, which token_maker /
    # artifacts_matter read, and the clause's other type words would pass for
    # them.
    reads_clause: bool = False
    # Where the verb's own object starts ("destroy", "damage … to", "counters
    # on"), for the marks bound to that object (``TARGET_OBJECT`` /
    # ``EACH_OBJECT``) rather than to the whole clause.
    object_verb: str = ""
    # Recover the verb even inside a replacement clause ("would … instead"): only
    # where the replacement's own effect IS the verb's effect (Words of Waste's
    # "each opponent discards a card instead", a die-roll or coin-flip modifier).
    in_replacements: bool = False
    # The words that name a player other than you as the verb's doer or
    # recipient, or as the owner of the cards it acts on (the ``OTHER_PLAYER``
    # mark): each verb names them its own way ("target player draws", "discard
    # all cards from their hand", "deals 2 damage to that player").
    other_player: str = ""
    # Write the reading to the node's ``clause`` field, keeping the overlay's own
    # ``scope`` / ``subject`` / ``zones``: a token node's ``subject`` is the
    # token's own types, which token_maker / artifacts_matter read.
    into_clause: bool = False
    # Read only the type words that precede "token(s)" in their sentence — the
    # created token's own types ("create a tapped Powerstone token") — the
    # artifact-token subtypes (Treasure, Map, Junk …) among them.
    token_types: bool = False
    # Keep the clause's reading with no row's own reads (:func:`read_clause`)
    # on the node's ``bare_reading``, beside the overlay's decoration this row
    # keeps (``reads_clause`` False): whose objects a fight names, which the
    # links read (CR 701.14a).
    bare_reading: bool = False


# ADR-0038 token allowlist — grows per-key with corpus measurement + pinned
# tests; empty at introduction (behavior-neutral).
ALLOWLIST: dict[str, TokenRule] = {
    # (RETIRED at the phase v0.23.0 bump, task #84: the "discover" ACTION
    # idiom row, CR 701.57 — Curator of Sun's Creation's "discover again for
    # the same value" re-trigger now parses natively as a typed ``Discover``
    # node with a ``TriggeringDiscoverValue`` mana_value_limit, and the row's
    # re-census found zero remaining Unimplemented-discover residues
    # corpus-wide.)
    # evasion-denial idiom (CR 509.1b/702.14): "can be blocked as though
    # it/they didn't have [landwalk/those abilities]" — an anti-evasion
    # static (Staff of the Ages) whose own static parser fails, leaving an
    # Unimplemented parse-failure residue (still role=effect) the typed
    # IgnoreLandwalkForBlocking static read never reaches. Matched via
    # clause_grammar.static_token (the STATIC_TOKENS table), not the
    # imperative-verb grammar.
    "evasion_denial": TokenRule(concept="evasion_denial", category="evasion_denial"),
    # end-the-turn ACTION idiom (CR 725): "(may) end the turn" — expedite
    # the rest of the turn. Obeka's player-scoped grant ("The player whose
    # turn it is may end the turn") leaves an Unimplemented effect phase
    # doesn't structure; the shared grammar's "the player whose turn it is "
    # subject peel + "end the turn" verb tag re-decorates it so the typed
    # effect_concepts("end_the_turn") read sees it directly.
    "end_the_turn": TokenRule(concept="end_the_turn", category="end_the_turn"),
    # roll-a-die ACTION idiom (CR 706): "roll a d20", "roll two d8 and choose
    # one result", "roll the planar die". A spell/cost-form die roll ("the
    # *Endeavor cycle", Six-Sided Die, Danse Macabre's sacrifice-then-roll)
    # leaves the roll itself as an Unimplemented effect phase doesn't
    # structure (the consequence that follows often DOES parse) — the
    # grammar's "roll_die" token re-decorates it so the dice_makers lane's
    # typed effect_concepts("roll_die") read (CR 706) sees it directly.
    "roll_die": TokenRule(
        concept="roll_die", category="roll_die", in_replacements=True
    ),
    # coin-flip idiom (CR 705.1/705.3): "flip a coin" (Molten Sentry's modal
    # ETB flip) / a flip-fixing static ("Two-Headed Coin — the first time
    # you flip ..., those coins come up heads and you win those flips" —
    # Edgar, King of Figaro). Matched via clause_grammar.static_token (the
    # STATIC_TOKENS table, mirroring the OLD-IR ``_COIN`` regex), not the
    # imperative-verb grammar (a flip-fixing static never itself instructs
    # a plain "flip" the way SIMPLE_VERB's other rows do). Maps to the
    # concept a typed coin flip carries ("flip_coin") so the
    # coin_flip lane's ordinary ``effect_concepts("flip_coin")`` read
    # covers the recovered node with no special-case.
    "coin_flip": TokenRule(
        concept="flip_coin", category="coin_flip", in_replacements=True
    ),
    # opponent cast-lock idiom (CR 601.3/604.1): "each opponent can't cast
    # noncreature spells with mana value greater than ..." (Lavinia,
    # Azorius Renegade) -- maps straight to the REAL "stax_taxes" concept
    # so the ordinary stax lane's iter_concepts() read covers the
    # recovered node with no special-casing (ADR-0038: the synth_* marker
    # namespace retires; a recovered node earns its real concept name).
    "stax_cast_lock": TokenRule(concept="stax_taxes", category="restriction"),
    # opponent spell-tax idiom (CR 601.2f): "A spell cast by an opponent this
    # way costs {2} more to cast" (Soul Partition, parked by phase v0.133.0)
    # -- the same real "stax_taxes" concept the cast lock above decorates.
    "opponent_spell_tax": TokenRule(concept="stax_taxes", category="restriction"),
    # fight ACTION idiom (CR 701.14a): "~ fights up to one target creature"
    # (Gimli, Mournful Avenger's third-resolution rider) / a Saga modal
    # bullet ("Fight! — ~ fights up to one target creature an opponent
    # controls" — Summon: Magus Sisters). Maps to the native Fight tag's
    # own concept ("fight") so the fight_makers lane's ordinary
    # effect_concepts("fight") read covers the recovered node with no
    # special-case.
    "fight": TokenRule(concept="fight", category="fight", bare_reading=True),
    # The conjure ACTION idiom (Alchemy; the digital supplement's DD2.1: a
    # conjured card is a real card, "not a token and not a copy"): the native
    # Conjure tag's own concept, which conjure_makers reads — never make_token.
    "conjure": TokenRule(concept="conjure", category="conjure"),
    # reveal/exile-until-a-condition dig idiom (CR 701.13/701.20a): "reveal
    # cards from the top of your library until you reveal ..." (Mass
    # Polymorph, Synthetic Destiny) / "Reveal cards from the top of your
    # library until you decide to stop" (Push Your Luck) / a
    # replacement-wrapped "instead exile cards from the top of your library
    # until ..." (Unpredictable Cyclone). Maps to the native RevealUntil /
    # ExileFromTopUntil tags' own concept ("reveal_until") so the
    # dig_until lane's ordinary structural arm covers the recovered node
    # with no special-case — the grammar's "your library"-gated match
    # already establishes the digger is YOU (the same direction the typed
    # path's ``reveal_until_player`` reads off the node's own ``player``
    # field), so the lane trusts a recovered node unconditionally (see
    # ``tree_synthesis._arm_dig_until``'s ``c.recovered_by`` branch).
    "dig_until": TokenRule(concept="reveal_until", category="dig_until"),
    # phasing ACTION idiom (CR 702.26a): "phase(s) out" / "phase(s) in" as an
    # imperative instruction (Dream Fighter, Spectral Adversary, The Phasing
    # of Zhalfir) — maps to the native PhaseOut/PhaseIn tags' own concept
    # ("phasing") so the phasing_makers lane's ordinary
    # ``tree.effect_concepts("phasing")`` read covers the recovered node
    # with no special-case.
    "phasing": TokenRule(concept="phasing", category="phasing"),
    # hand-revealed idiom (CR 402.3's disclosure family): "plays with
    # {their/its} hand revealed" (Sen Triplets, Stromgald Spy). Maps to
    # the native RevealHand static mode's own concept ("reveal_hand") so
    # the hand_disruption lane's static arm covers it — the recovered
    # node's own ``.node`` carries no target field to re-check (it is
    # still the phase Unimplemented wrapper), so the lane trusts a
    # recovered node unconditionally via ``recovered_by`` (the STATIC_
    # TOKENS regex's third-person-only gate already establishes the
    # digger is NOT you).
    "hand_revealed": TokenRule(concept="reveal_hand", category="hand_disruption"),
    # ADR-0038 deferral sweep unit 4: the IMPERATIVE "reveal(s) {their/his
    # or her/its} hand" ACTION idiom (Alhammarret, High Arbiter: "each
    # opponent reveals their hand. You choose the name of a nonland card
    # revealed this way." — a two-sentence blob phase parks whole as ONE
    # Unimplemented node, no other residue). Maps to the same
    # "reveal_hand" concept as the STATIC hand_revealed idiom above so the
    # hand_disruption lane's existing ``concept == "reveal_hand"`` arm
    # covers it with no special-case; the recovered node's ``.node``
    # carries no target field of its own to re-check, so the lane trusts
    # a recovered node unconditionally (the grammar's third-person-only
    # gate already establishes the digger is NOT you).
    "reveal_hand": TokenRule(concept="reveal_hand", category="hand_disruption"),
    # ADR-0038 W4 giants (lifeloss_makers): the life-LOSS ACTION idiom (CR
    # 119.3): "[Target player/opponent] loses N life" / "you lose life equal
    # to X" as the clause's OWN main verb — a computed-amount loss ("Target
    # opponent loses 5 life unless..." — Remorseless Punishment; "loses life
    # equal to the difference between..." — Jaws of Defeat; "loses 2 life and
    # you gain 2 life" inside a conditional — Knights of the Black Rose;
    # "loses life equal to the number of creatures attacking them" — Within
    # Range; "loses life equal to the damage already dealt" — Final
    # Punishment) or an "unless"-guarded drain (Remorseless Punishment) leaves
    # the whole clause as an Unimplemented residue phase's own amount-ref
    # grammar can't structure. Distinct from a "lost life this turn"
    # CONDITION reference (Savage Gorger, Rakdos, Lord of Riots) — that shape
    # phase parses into its OWN typed consequence node (PlaceCounter,
    # Surveil, cost-reduction, …) with a condition wrapper, never an
    # Unimplemented residue, so it never reaches this table (verified:
    # ADR-0038 W4 giants corpus check, 0 false hits). Maps to the native
    # LoseLife tag's own concept ("lose_life") so the lane's ordinary
    # ``effect_concepts("lose_life")`` read covers the recovered node with no
    # special-case.
    # Its reading goes to ``clause`` (the overlay's scope stays): a self-loss
    # opens on the instruction or on "you" (``IMPERATIVE`` — Lord Skitter's
    # Blessing's "you lose 1 life and you draw an additional card").
    # ``OTHER_PLAYER``: the loss is another player's, whatever opens the clause
    # ("you gain that much life and attacking player loses that much life" —
    # Souls of the Faultless, a defender: the attacking player is an opponent,
    # CR 508.1a).
    "lose_life": TokenRule(
        concept="lose_life",
        category="lose_life",
        reads_clause=True,
        into_clause=True,
        other_player=(
            r"\b(?:target (?:player|opponent)|each opponent|an opponent"
            r"|that player|(?:attacking|defending) player|its controller)"
            r" loses\b"
        ),
    ),
    # ADR-0038 post-giants main-session batch: the token-creation ACTION
    # idiom (CR 701.7 "Create" keyword action; CR 111.2 token ownership;
    # CR 205.3g predefined artifact-token subtypes): "create a red Aura
    # enchantment token named ... attached to that creature" (Smoke
    # Spirits' Aid — the whole for-each-target clause parks as ONE
    # Unimplemented residue; phase's token grammar can't structure the
    # named-Aura-attached shape). The grammar's "create" verb row already
    # discriminates create-a-COPY (the "clone" token, ahead of this row in
    # _VERB order) so a token-copy clause never lands here — the
    # token_copy_makers boundary holds by grammar order. Maps to the
    # native Token tag's own concept ("make_token") so token_maker /
    # enchantments_matter / every make_token-reading lane's ordinary
    # effect_concepts read covers the recovered node with no special-case.
    # Its reading goes to ``clause`` (:attr:`TokenRule.into_clause`): the token's
    # own types and whether another player creates it (CR 111.2: the creator
    # owns the token).
    "make_token": TokenRule(
        concept="make_token",
        category="make_token",
        reads_clause=True,
        into_clause=True,
        token_types=True,
        other_player=(
            r"\b(?:target opponent|each opponent|an opponent|target player"
            r"|that player|its controller)\b[^.]*\bcreates?\b"
            # a residue cut after its subject: "who voted for a choice you voted
            # for creates a Treasure token" (Erestor of the Council's "each
            # opponent who …")
            r"|^who\b[^.]*\bcreates?\b"
        ),
    ),
    # ADR-0038 post-giants main-session batch: the discard ACTION idiom
    # (CR 701.8a): "discard a card unless <condition>" — the giants-wave
    # discard_outlet agent's ONLY remaining class (Timeline Inquiry,
    # Waterbending Lesson, Tainted Indulgence, Oblivious Bookworm,
    # Wonderscape Sage: a period-separated "Draw N cards. Then discard a
    # card unless ..." tail phase parks whole as one Unimplemented
    # residue). Corpus census at introduction: 22 residues tokenize to
    # "discard"; several are OPPONENT-directed ("each opponent discards" —
    # Bladecoil Serpent; "Target player discards" — Tainted Specter), and
    # a recovered node carries NO typed target — so every lane reading
    # recovered discard nodes MUST direction-gate on the seam's
    # ``OTHER_PLAYER`` mark, never trust scope alone: another player discards,
    # or the cards are theirs (a truncated subject leaves "discard all cards
    # with that name revealed this way" — Nebuchadnezzar — or "… spliced onto
    # that spell" — Minamo's Meddling). Its reading goes to ``clause`` like
    # ``make_token``'s, keeping the overlay's own scope.
    "discard": TokenRule(
        concept="discard",
        category="discard",
        in_replacements=True,
        reads_clause=True,
        into_clause=True,
        other_player=(
            r"\b(?:target (?:player|opponent)|each opponent|that player|the player"
            r"|its controller|their hand|revealed this way|spliced|can't)\b"
        ),
    ),
    # ADR-0038 post-giants main-session batch: the card-draw ACTION idiom
    # (CR 121.1): "draw cards equal to <computed amount>" / "For each
    # <thing>, draw a card" — amount-computed or per-thing draws phase's
    # own grammar can't structure (Curse of Surveillance, Arcane Endeavor,
    # Mob Verdict, Skull Raid; census: 29 residues tokenize to "draw").
    # A salvaged first attempt at this row was TRIMMED for flipping two
    # pinned boundary tests; the difference here is the seam guard below
    # (the two NON-draw senses: "the game is a draw" — Divine
    # Intervention — and "draw step" timing references — Elfhame
    # Sanctuary) plus lane-level recipient gates verified by the all-key
    # corpus diff. Recipient hazards are real (Forget / Soldevi Sentry
    # draw for the OTHER player), so lanes reading recovered draw nodes
    # must direction-gate. The seam decorates the clause's reading (a bulk
    # count is ``MANY``; ``OTHER_PLAYER``: another player draws, alone or beside
    # you — "you and the attacking player each draw a card").
    "draw": TokenRule(
        concept="draw",
        category="draw",
        reads_clause=True,
        other_player=(
            r"\b(?:target (?:player|opponent)s?"
            r"|(?:its|their|that|the) (?:controller|owner)s?"
            r"|\w+'s (?:controller|owner)s?|that player|they"
            r"|(?:attacking|defending) player)\b"
            r"(?:(?!\bif\b|\bunless\b)[^.,;])*?\bdraws?\b"
            # the player a draw count names ("draw a card for each creature
            # another target player controls" — Biomantic Mastery) is no drawer
            r"|\bdraws?\b(?:(?!\bif\b|\bunless\b|\bfor each\b|\bequal to\b)"
            r"[^.,;])*?\b"
            r"(?:target (?:player|opponent)s?"
            r"|(?:its|their|that|the) (?:controller|owner)s?"
            r"|\w+'s (?:controller|owner)s?|that player|they)\b"
            r"|\byou and\b(?:(?!\bif\b|\bunless\b)[^.,;])*?\beach draws?\b"
        ),
    ),
    # ADR-0038 W5 tails (direct_damage): the deal-damage ACTION idiom (CR
    # 120.1/120.3): "deal[s] damage ... equal to <computed amount> ..." —
    # an amount phase's own ``Ref``/``Qty`` grammar can't structure at all
    # (a total-power sacrifice tally — Soulblast, Burn at the Stake; a
    # per-thing count — Mjölnir Storm Hammer, Molten Psyche, Fateful
    # Tempest; a modal/table row inside one triggered ability — Iron
    # Mastiff's d20 chart) leaves the WHOLE clause as an Unimplemented
    # residue (unlike the ``lose_life``/``draw`` rows above, a computed
    # ``DealDamage`` amount is common enough that phase drops the clause
    # entirely rather than parking a partial typed node — corpus census at
    # introduction: 85 residues tokenize to "damage" corpus-wide, 29
    # overlap direct_damage's residual tail). Maps to the native
    # ``DealDamage``/``DamageAll``/``DamageEachPlayer`` tags' own concept
    # ("deal_damage") so ``direct_damage``'s ordinary
    # ``effect_concepts("deal_damage")`` read reaches the recovered node —
    # but a recovered node carries NO typed ``target`` field
    # (:func:`~mtg_utils._card_ir.crosswalk.effect_reaches_player` needs
    # one), so the lanes read the recipient off the seam's decoration
    # (``ANY_TARGET`` / ``PLAYER`` / ``TARGETED`` and the type words;
    # ``OTHER_PLAYER``: the damage can reach a player other than you — any
    # target, each opponent, target / that / defending player, a permanent's
    # controller). The OTHER four
    # ``deal_damage`` consumers (``damage_equal_power``, the combat-trio's
    # ``creature_ping``/``symmetric_damage_each``/``aoe_ping``,
    # ``typed_enters_punish``, ``removal``) all gate on
    # ``tag_of(c.node) == "DealDamage"``/``"DamageAll"``/``"DamageEachPlayer"``
    # first, so a recovered ``Unimplemented`` node (tag never matches) is a
    # silent no-op for them — verified via the full-corpus ALL-KEY diff, 0
    # changed idents outside ``direct_damage``.
    "damage": TokenRule(
        concept="deal_damage",
        category="damage",
        reads_clause=True,
        object_verb=r"damage\b[^.]*?\bto",
        other_player=(
            r"\bany (?:other )?target\b|\beach opponent\b|\bthat player\b"
            r"|\bdefending player\b|\btarget player\b"
            # an intervening-if burn to the damaged creature's controller
            # (Consuming Ferocity, Enchanter's Bane): a permanent's controller,
            # CR 110.2
            r"|\bto (?:its|that (?:creature|permanent)'s) controller\b"
        ),
    ),
    # ADR-0039 W8 grammar sprint (task #82): the counter TALLY idiom (CR
    # 122.1/701.6a): "count the number of X counters on <filter>" (Rumbling
    # Ruin's ETB, whose result feeds a following-sentence threshold phase's
    # own amount-ref grammar can't structure). Generic across counter kind
    # — maps to its own concept so no unrelated lane's ordinary
    # ``effect_concepts`` read picks it up by accident; ``plus_one_matters``
    # reads it via a dedicated ``recovered_by`` arm, kind-gated on the raw
    # (the "draw"/"discard"/"damage" recovered-node raw-read precedent — a
    # recovered node carries no typed counter-kind field to re-check).
    "count_operand": TokenRule(concept="count_operand", category="count_operand"),
    # ADR-0039 grammar sprint (task #82): the ellipsis REPEAT-for-another-
    # player construct (CR 608.2h): "<player> does the same" (The Wedding
    # of River Song's "Draw two cards, then you may exile a nonland card
    # … Then target opponent does the same."). Maps to the REAL "draw"
    # concept (not a dedicated marker) so ``target_player_draws``'s
    # ordinary ``effect_concepts("draw")`` walk picks it up, but with its
    # OWN ``recovered_by`` marker (never "draw") so the lane can gate it
    # separately: the token's raw carries no verb at all (just the peeled
    # subject's tail), so the direction/kind comes from the SAME-unit
    # self-tagged Draw SIBLING (the existing "you and X each draw" pairing
    # precedent), not a text re-scan.
    "ellipsis_repeat": TokenRule(concept="draw", category="draw"),
    # task #np_gyfam: graveyard recursion (CR 400.7/701.17a) inside a
    # for-each LOOP phase drops entirely (a for-each-color / for-each-vote
    # "return a card from your graveyard to your hand" repeat construct —
    # All Suns' Dawn, Rogues' Gallery, Travel Through Caradhras's
    # Mines-of-Moria branch). Own dedicated concept (not the native
    # "bounce"/"change_zone" a real ChangeZone node would carry) since a
    # recovered node has no typed origin/destination fields for
    # ``change_zone_dirs`` to read — ``_graveyard_makers``/
    # ``graveyard_return_direction`` trust a ``graveyard_return``-recovered
    # node unconditionally (the grammar's own "graveyard ... hand" gate
    # already establishes the direction), the same trust the "reveal_hand"/
    # "dig_until" rows extend their own recovered concepts. NOTE
    # (no-postponement integration): the ``graveyard_return`` grammar arm
    # (clause_grammar.py's ``_RETURN`` alt) is tried BEFORE the ``bounce``
    # arms below, so any clause naming both "graveyard" and "hand" tokenizes
    # here, not as "bounce" — the sibling row below is reached only by
    # bounce clauses that never mention "graveyard" at all (Quarry Colossus,
    # Psychic Pickpocket), so the two rows are disjoint in practice, not
    # merely in key-name.
    "graveyard_return": TokenRule(
        concept="graveyard_return", category="graveyard_return", reads_clause=True
    ),
    # np_boons task #3 (Comet, Stellar Pup): the return-to-hand/owner ACTION
    # idiom (CR 400.4/404) — "return a card ... from your graveyard to your
    # hand" as a numbered planeswalker die-outcome's OWN clause (each outcome
    # is its own Unimplemented node WITH a full description — a textbook
    # route-(i) residue, not a dropped-clause gap). Maps to the REAL
    # "change_zone" concept (not a dedicated marker) so ``graveyard_makers``'s
    # ordinary ``effect_concepts("change_zone")`` walk reaches it, but a
    # recovered node carries no typed ``origin``/``destination`` fields for
    # ``change_zone_dirs`` to read (same gap ``discard``/``draw``/``damage``
    # already document) — every consumer of this heavily-shared concept name
    # already discriminates via ``tag_of``/``change_zone_dirs`` first (both
    # silently False/None for an Unimplemented node), so a recovered node is a
    # no-op for all of them except ``graveyard_makers``, which gets its OWN
    # ``recovered_by == "bounce"`` raw-gated arm (the recovered-node raw-read
    # precedent — direction/origin decided from the raw text, never trusted
    # blind). Also the sole route by which ``wants_cloning``'s
    # ``is_clone_value_effect`` (``_CLONE_ETB_VALUE`` includes "change_zone"/
    # "bounce" by concept name) sees a bare bounce-to-hand ETB with no
    # graveyard involvement at all (Quarry Colossus's tuck-to-library,
    # Psychic Pickpocket's connive-then-bounce) — unaffected by the
    # ``graveyard_return`` row above since neither mentions "graveyard".
    "bounce": TokenRule(
        concept="change_zone",
        category="bounce",
        reads_clause=True,
        object_verb=r"return|put",
    ),
    # Phase v0.104.0 fails closed on clauses it can't fully represent (an
    # intervening-if, a granted ability's reference to its granter, a counter
    # tail …) and parks the whole effect as an ``Unimplemented`` residue named
    # for the shape. The shared grammar still names the verb (it peels the
    # "if …," prefix), so each verb earns the concept its native effect tag
    # carries, and the seam decorates the clause's reading (:func:`read_clause`)
    # for the lanes to test. A key the clause's SECOND verb carries ("…, and
    # there is an additional combat phase" after an untap) is a ledger row, not
    # a read of the first verb's node. Recovery runs only on ``Unimplemented``
    # nodes, so a phase fix retires it with no ledger row.
    # ``reanimate`` names no zone of its own: the grammar's "put/return …
    # onto the battlefield" token fires from a hand, exile or a spellbook
    # too, so ``zones`` is the clause's own (``Graveyard`` only when named).
    "reanimate": TokenRule(
        concept="change_zone", category="reanimate", reads_clause=True
    ),
    "place_counter": TokenRule(
        concept="place_counter",
        category="place_counter",
        reads_clause=True,
        object_verb=r"counters? on",
    ),
    "destroy": TokenRule(
        concept="destroy", category="destroy", reads_clause=True, object_verb="destroy"
    ),
    "exile": TokenRule(
        concept="change_zone", category="exile", reads_clause=True, object_verb="exile"
    ),
    "gain_control": TokenRule(
        concept="gain_control", category="gain_control", reads_clause=True
    ),
    "tap": TokenRule(
        concept="tap_untap", category="tap", reads_clause=True, object_verb="tap"
    ),
    "untap": TokenRule(
        concept="tap_untap", category="untap", reads_clause=True, object_verb="untap"
    ),
    # ``OTHER_PLAYER``: another player scries — the subject of a later part
    # ("… then an opponent creates two Treasure tokens and they scry 2" —
    # Ingenious Mastery's part "they scry 2").
    "scry": TokenRule(
        concept="scry",
        category="scry",
        reads_clause=True,
        other_player=(
            r"^(?:they|that player|its controller|each opponent"
            r"|target (?:player|opponent))\b[^.,;]*\bscry\b"
        ),
    ),
    "spell_copy": TokenRule(
        concept="copy_spell", category="copy_spell", reads_clause=True
    ),
    "counter_move": TokenRule(
        concept="move_counters", category="counter_move", reads_clause=True
    ),
    # A counter removal the clause performs ("remove a time counter from each
    # other card you own in exile" — Alaundo the Seer, parked by phase v0.131.0
    # as ``unparsed_verb_arguments``); ``zones`` names where the objects sit
    # (``Exile`` for a card in exile). It earns no concept a doer lane reads
    # (``OTHER``): the native ``remove_counter`` readers gate on the removed
    # counter's kind, which a parked node doesn't carry (``any_counter_makers``
    # would read every niche removal as a kindless one). ``exile_matters`` reads
    # the token itself.
    "remove_counter": TokenRule(
        concept=OTHER,
        category="remove_counter",
        reads_clause=True,
        object_verb=r"counters? from",
    ),
    "cast_from_zone": TokenRule(
        concept="cast_from_zone", category="cast_from_zone", reads_clause=True
    ),
    "clone": TokenRule(concept="copy_token", category="clone", reads_clause=True),
    "sacrifice": TokenRule(
        concept="sacrifice", category="sacrifice", reads_clause=True
    ),
    "mill": TokenRule(concept="mill", category="mill", reads_clause=True),
    # Blight (CR 701.68a: put N -1/-1 counters on a creature you control):
    # Sinister Gnarlbark's "draw a card and blight 1", parked whole as an
    # ``unparsed_verb_arguments`` residue, its blight the clause's later
    # instruction. ``crosswalk.blight_placements`` reads it beside phase's own
    # ``BlightEffect``; ``OTHER_PLAYER``: another player blights ("each opponent
    # blights 1" — High Perfect Morcant, whose blight phase types). Census
    # (phase v0.118.0): 1 residue.
    "blight": TokenRule(
        concept="blight",
        category="blight",
        reads_clause=True,
        other_player=(
            r"\b(?:each opponent|target (?:player|opponent)|that player|they)"
            r"\s+blights\b"
        ),
    ),
    "lose_game": TokenRule(
        concept="lose_game", category="lose_game", reads_clause=True
    ),
}


# ── The redirect, the counter bonus, the exile instead and the shrink ───────────
# Four idioms phase parks whole (``clause_grammar.REPLACEMENT_TOKENS`` /
# its ``debuff`` static row; each row states its corpus precision). Each earns a
# concept of its own that only its lane reads (``recovered_by``), so no other
# ``deal_damage`` / ``place_counter`` / ``pump`` reader picks it up — a redirect
# is never burn, so the removal lanes and the 2HG scan's removal reach never see
# one.
ALLOWLIST.update(
    {
        # CR 614.9 redirection: ``damage_redirect`` reads it. ``OTHER_PLAYER`` is
        # the damage moved onto a creature's controller (Treacherous Link's curse,
        # Megatron's excess damage) — a punisher shielding nothing of yours.
        "damage_redirect": TokenRule(
            concept="redirect_damage",
            category="damage_redirect",
            in_replacements=True,
            reads_clause=True,
            other_player=(
                r"\bdealt to (?:its|that (?:creature|permanent)'s) controller\b"
            ),
        ),
        # A spell exiled instead of going to a graveyard (CR 614.1a):
        # ``crosswalk.diverts_from_graveyard`` reads it.
        "exile_instead": TokenRule(
            concept="exile_instead", category="exile_instead", in_replacements=True
        ),
        # A "that many plus N" counter-placement bonus (CR 122.1, 614.1a):
        # ``counter_replace_bonus`` / ``counter_doubling`` read it, beside their
        # typed ``AddCounter`` replacement arm.
        "counter_bonus": TokenRule(
            concept="counter_bonus",
            category="counter_bonus",
            in_replacements=True,
            reads_clause=True,
        ),
        # A -X/-X shrink phase's static parser failed on (CR 613.4c):
        # ``debuff_makers`` reads it.
        "debuff": TokenRule(
            concept="debuff",
            category="debuff",
            reads_clause=True,
        ),
    }
)
# The burn's object is a target after a "you and" recipient too: Ian the
# Reckless's "deal damage equal to its power to you and any target" (CR 115.4),
# so the removal lane reads it like any other "to any target" residue. Corpus
# precision (commander-legal, phase v0.104.0): it marks exactly 2 more nodes
# ``TARGET_OBJECT`` — Ian the Reckless and Volcano Hellion ("to you and target
# creature").
ALLOWLIST["damage"] = replace(
    ALLOWLIST["damage"], object_verb=r"damage\b[^.]*?\bto(?: you and)?"
)


# ── Recovered keyword heads and resource events ────────────────────────────────
# Keyword actions and resources phase v0.104.0 parks as residues. Each earns the
# concept its native node decorates to, and the shared reads
# (``crosswalk.keyword_action_events`` / ``keyword_resource_events`` /
# ``keyword_counter_placements``) read the token itself (``recovered_by``), so
# every lane over them — counters, tokens, connive, energy, foretell — sees it.
ALLOWLIST.update(
    {
        # CR 701.50a connive / 701.47a amass / 701.16a investigate (a Clue), each
        # the verb of a ``where_x_binding`` residue: Mask of the Schemer's "it
        # connives X", Fall of Cair Andros's "amass Orcs X". Investigate is also
        # the verb of a residue in a quoted grant (Antique Collector).
        "connive": TokenRule(concept="connive", category="connive"),
        # Seek (DD3, the digital supplement) phase parks (Discover the Formula,
        # Herald's Reveille): the native ``Seek`` concept seek_matters reads.
        "seek": TokenRule(concept="seek", category="seek"),
        "amass": TokenRule(concept="amass", category="amass"),
        "investigate": TokenRule(concept="investigate", category="make_token"),
        # CR 702.82a devour: Thromok the Insatiable's "Devour X, where X is …".
        "devour": TokenRule(concept="devour", category="devour"),
        # CR 107.14 energy: "you get X {E}" / "an amount of {E} equal to …"
        # (Overclocked Electromancer, Robobrain War Mind, The Motherlode), and an
        # energy payment (``clause_grammar``'s ``energy_payment`` static row). A
        # replacement that adds {E} (Izzet Generatorium's "that many plus one")
        # stays out: it rewards the makers rather than being one.
        "gain_energy": TokenRule(concept="gain_energy", category="energy"),
        "energy_payment": TokenRule(concept="pay_energy", category="pay_cost"),
        # A spell's discount of itself, a second sentence phase parks as its own
        # residue (Geistlight Snare's "It also costs {1} less to cast if you
        # control an enchantment"): no class reducer (CR 601.2f).
        "self_discount": TokenRule(concept="self_discount", category="self_discount"),
        # CR 702.143a foretell: decorated as the ``cast_from_zone`` row decorates
        # (the grammar's foretell row fed that token until it had its own name);
        # the foretell lanes read the token itself.
        "foretell": TokenRule(
            concept="cast_from_zone", category="cast_from_zone", reads_clause=True
        ),
    }
)


def _binding_sentence(c: ConceptNode, unit: AbilityUnit | None) -> str | None:
    """The sentence ``c``, a ``where_x_binding`` residue, was cut from in its
    unit's own ``description`` (``clause_grammar.binding_sentence``). ``None``
    when ``c`` is no such residue or the description doesn't hold it verbatim."""
    if unit is None or not residue_is(c.node, "where_x_binding") or not c.raw:
        return None
    desc = getattr(unit.node, "description", None)
    return binding_sentence(c.raw, desc) if isinstance(desc, str) else None


# An X an instruction names ("connives X", "+X/+X", "{X} less", "top X cards").
_X_RX = re.compile(r"(?<![A-Za-z])X(?![A-Za-z])")
# An item of a comma-joined instruction list ("it deals X damage to any target,
# target player draws X cards, and you gain X life").
_LIST_ITEM_RX = re.compile(r",\s+(?:and\s+)?")
_THEN_RX = re.compile(r",?\s+then\s+", re.IGNORECASE)


def _x_instruction(
    sentence: str, table: dict[str, TokenRule], *, nth: int = 0, after: int = 0
) -> str | None:
    """The part of a binding's sentence to read for the verb X belongs to: the
    sentence up to its binding when its first instruction names X ("Whenever …
    deals combat damage to a player, it connives X"), else the later instruction
    that does ("Destroy all artifacts you don't control, then exile the top X
    cards of your library" — Anzrag's Rampage: the exile, never the destroy).
    The binding itself ("where X is …") is never part of it: what it counts is
    no detail of the verb (Bound's "Return up to X cards from your graveyard to
    your hand, where X is the number of colors that creature was" returns
    cards, not creatures). ``nth`` picks a later instruction naming X, for the
    ``nth`` residue phase parked for the same binding ("it deals X damage to any
    target, target player draws X cards, and you gain X life, where X is …" —
    Niv-Mizzet, Guildpact: one residue per verb); ``after`` is where the
    sentence's typed trigger condition ends (:func:`trigger_condition_end`), so
    the instruction is the effect alone ("When ~ is turned face up, it deals X
    damage to target opponent" — Concert Kaboomist: the condition is phase's
    ``TurnFaceUp`` mode, never part of the effect). An instruction on "the top
    X cards" after one on your library is read with the library it elides
    (:func:`with_elided_library`: Magus of the Mind's "Shuffle your library,
    then exile the top X cards" exiles the top of your library). ``None`` when no
    instruction names X. An instruction starts at a sentence break, at "then",
    where :func:`_later_clauses` reads a verb, or at an item of a comma-joined
    list the grammar reads a verb at."""
    binding = WHERE_X_BINDING_RX.search(sentence)
    head = sentence[: binding.start()] if binding else sentence
    starts = sorted(
        {
            after,
            *(
                start
                for start in (
                    *(m.end() for m in SENTENCE_BREAK_RX.finditer(head)),
                    *(m.end() for m in _THEN_RX.finditer(head)),
                    *(start for start, _part in _later_clauses(head, table)),
                    *(
                        m.end()
                        for m in _LIST_ITEM_RX.finditer(head)
                        if (parse_clause(head[m.end() :]) or "") in table
                    ),
                )
                if start > after
            ),
        }
    )
    named = [
        with_elided_library(head[:begin], head[begin:end].strip().rstrip(" ,."))
        for begin, end in zip(starts, [*starts[1:], len(head)], strict=True)
        if _X_RX.search(head, begin, end)
    ]
    return named[nth] if nth < len(named) else None


def _typed_trigger_head(sentence: str, described_by: AbilityUnit | None) -> int:
    """Where ``sentence``'s trigger condition ends when ``described_by`` is a
    trigger phase typed (its ``mode`` a plain string — ``DamageDone``,
    ``TurnFaceUp``): the parked residue is then the effect alone, and the
    condition's words ("deals combat damage", "is turned face up") no part of
    it. ``0`` otherwise — an ``Unknown`` mode, an ability, a granted body read
    from its granter's description."""
    if described_by is None or described_by.origin != "trigger":
        return 0
    if not isinstance(getattr(described_by.node, "mode", None), str):
        return 0
    return trigger_condition_end(sentence)


def _recover_binding_sentence(
    c: ConceptNode,
    table: dict[str, TokenRule],
    unit: AbilityUnit | None,
    described_by: AbilityUnit | None,
    siblings: tuple[ConceptNode, ...],
) -> ConceptNode | None:
    """``c``, a ``where_x_binding`` residue, recovered as the verb its X belongs
    to (:func:`_x_instruction`, over the sentence :func:`_binding_sentence`
    finds in ``described_by``'s description). Phase parks only the binding and
    drops that verb, unless it typed the verb beside the residue
    (:func:`_types_the_verb`): that ability keeps its own, and the residue stays
    a residue. Phase parks one residue per verb that names X ("draw X cards,
    then … put up to X land cards …": Starfleet Communicator; Niv-Mizzet,
    Guildpact's damage and draw), so the ``n``-th residue holding the same
    binding reads the ``n``-th instruction naming X."""
    sentence = _binding_sentence(c, described_by)
    earlier = siblings[: next(i for i, s in enumerate(siblings) if s is c)]
    nth = sum(
        1
        for other in earlier
        if residue_is(other.node, "where_x_binding") and (other.raw == c.raw)
    )
    text = (
        _x_instruction(
            sentence, table, nth=nth, after=_typed_trigger_head(sentence, described_by)
        )
        if sentence is not None
        else None
    )
    out = _recover(c, table, unit, text) if text is not None else None
    if out is None:
        return None
    # One sentence, one verb: an earlier residue of another kind that holds this
    # binding with its instruction already reads that verb ("spells you cast
    # from exile this turn cost {X} less to cast, where X is …": Commander Liara
    # Portyr's ``unparsed_quantity``).
    if any(
        tag_of(other.node) == "Unimplemented"
        and not residue_is(other.node, "where_x_binding")
        and c.raw in (other.raw or "")
        for other in earlier
    ):
        return None
    return None if any(_types_the_verb(other, out) for other in siblings) else out


#: The zone a recovered move's token sends its object to.
_MOVE_DESTINATION = {"exile": "Exile", "bounce": "Hand", "reanimate": "Battlefield"}


def _types_the_verb(other: ConceptNode, recovered: ConceptNode) -> bool:
    """Whether ``other`` is the typed effect ``recovered`` would repeat: a typed
    node of the same concept and, for a move, to the same zone. Anzrag's
    Rampage's "exile the top X cards of your library" is no repeat of the typed
    "put a creature card exiled this way onto the battlefield" beside it."""
    if other.concept != recovered.concept or tag_of(other.node) == "Unimplemented":
        return False
    destination = _MOVE_DESTINATION.get(recovered.recovered_by)
    return destination is None or change_zone_dirs(other.node)[1] == destination


_NON_DRAW_SENSE = re.compile(r"\bgame is a draw\b|\bdraw step\b", re.IGNORECASE)
# The prevention a parked-prevention residue's own clause states (CR 615.1a:
# effects that use the word "prevent").
_PREVENT_RX = re.compile(r"\bprevent", re.IGNORECASE)
# "damage"'s grammar token also matches two NON-burn-effect senses: a
# face-up REPLACEMENT clause that merely LISTS "deals damage" among several
# conditions a face-down creature would trigger (Illusionary Mask's "...
# assigns or deals damage, is dealt damage, or becomes tapped" — CR 707.4a
# turning-face-up, no independent damage effect at all) and a granted
# TRIGGERED ability's quoted CONDITION ("escapes with '... deals combat
# damage to a player, you may ...'" — Skyway Robber's Escape rider, both
# parsers failing on the same line). Neither is a CR 120.1 direct-damage
# EFFECT; reject at the seam so no lane ever sees them (corpus census: 2 of
# 85 "damage"-token residues, both non-commander-relevant to any migrated
# key today — rejected on principle, not measured harm).
_NON_DAMAGE_SENSE = re.compile(r"\bturned face up\b|\bcombat damage\b", re.IGNORECASE)


# "place_counter"'s grammar token also matches a counter REMOVAL ("remove all
# mire counters from a land" — Cyclopean Tomb's parked dies trigger, phase
# v0.104.0): the clause names counters but places none.
_NON_PLACE_COUNTER_SENSE = re.compile(
    r"\bremoves?\b[^.]*\bcounters?\b"
    # Biomancer's Familiar: "it adapts as though it had no +1/+1 counters on it"
    # changes how adapt checks; it places nothing itself.
    r"|\bas though it had no\b",
    re.IGNORECASE,
)
# A REPLACEMENT clause ("if … would die this turn, exile it instead" — Gut,
# Fanatical Priestess; Enduring Angel's "If your life total would be reduced to 0
# or less, instead … you lose the game", parked with phase's replacement-parser
# diagnostic) only modifies an event; its verb is no imperative, so the seam
# recovers nothing from it, whatever the token.
_REPLACEMENT_SENSE = re.compile(
    r"\bwould\b[^.]*\binstead\b|^Replacement pattern matched", re.IGNORECASE
)


# ── The recovered clause's reading (ADR-0038 amended at phase v0.104.0) ────────
# A recovered node is still phase's ``Unimplemented`` residue: no typed target,
# recipient or zone. So the lanes read the same facts their typed arms read off a
# real node, the seam reads them ONCE off the clause and decorates the node:
# ``subject`` carries the clause's object and recipient marks below, ``zones``
# the zones it names, and ``scope`` the side it names ("opponents" / "each";
# otherwise the overlay's own scope is kept). Lanes test these fields; no lane
# reads a recovered clause's text.

#: The card itself as what the clause moves, casts, exiles, sacrifices or copies:
#: "return this card", "put ~ onto the battlefield", "a copy of this creature", or
#: "it"/"them" after such a verb on an ability whose "it" starts out as the card
#: (:func:`_it_names_self`). Not a mention as the doer or a possessive ("~ deals",
#: "~'s power").
SELF = "Self"
#: The ``recovered_by`` of a prevention phase parks by shape
#: (``reads.PARKED_PREVENTION_RESIDUES``): no verb to recover, only its reading.
PARKED_PREVENTION = "parked_prevention"
#: Counters put on the card itself ("put a +1/+1 counter on ~", "put … counters on
#: itself"), or that it enters with ("~ enters with X +1/+1 counters on it").
ON_SELF = "OnSelf"
#: The clause opens on its instruction or on you as its doer ("sacrifice another
#: creature", "you lose 1 life"; after an "if …," condition or "you may"), so it
#: names no other player to act.
IMPERATIVE = "Imperative"
#: The object is qualified as yours ("you control", "your graveyard", "you own").
YOURS = "Yours"
#: The object is qualified as an opponent's ("an opponent controls", "you don't
#: control", "your opponents' graveyards").
THEIRS = "Theirs"
#: A player is the recipient ("to you", "to its controller", "to each opponent").
PLAYER = "Player"
#: "any [other] target" (CR 115.4 — a creature, player, planeswalker or battle).
ANY_TARGET = "AnyTarget"
#: The clause targets ("target …").
TARGETED = "Targeted"
#: The recovered verb's own object is a target ("tap target creature", "destroy up
#: to one target artifact", "deals 2 damage to any target") — not a target the
#: clause names elsewhere ("damage to the owner of target creature").
TARGET_OBJECT = "TargetObject"
#: The recovered verb's target object is qualified as yours ("deal damage to target
#: creature you control").
YOUR_TARGET = "YourTarget"
#: "each" / "all" — a mass object, no single choice; never an "each" that spreads
#: one verb over the clause's targets ("to each of up to X target creatures").
MASS = "Mass"
#: The recovered verb's own object is "each …" ("a +1/+1 counter on each creature
#: you control"), not a count elsewhere in the clause ("for each vote").
EACH_OBJECT = "EachObject"
#: The object is a card (in a zone), not a permanent.
CARD = "Card"
#: An amount scaled by power ("damage equal to its power").
POWER_SCALED = "PowerScaled"
#: More than one ("two or more", "X", "that many", "cards equal to").
MANY = "Many"
#: A count kept per object or player ("draw a card for each player who was dealt
#: combat damage" — Vivien's Stampede; "… equal to the number of …").
FOR_EACH = "ForEach"
#: A chooser other than you ("of defending player's choice").
OTHER_CHOOSER = "OtherChooser"
#: A player other than you does the verb, takes it, or owns the cards it acts on,
#: in the row's own words (:attr:`TokenRule.other_player`).
OTHER_PLAYER = "OtherPlayer"
#: The doer deals damage equal to its own power ("~ deals damage equal to
#: [twice] its power", "… to itself equal to its power"), not another object's
#: ("the power of the card returned this way").
OWN_POWER = "OwnPower"
#: Power is dealt to a creature ("… power to target creature", "to that
#: creature"), whoever's power it is.
POWER_TO_CREATURE = "PowerToCreature"
#: The clause quotes a tap ability that deals damage equal to its own power
#: ("{T}, Unattach ~: ~ deals damage equal to its power …" — Surestrike Trident's
#: grant; Iron Fist's "{T}: ~ deals damage equal to his power …").
TAP_ACTIVATION = "TapActivation"
#: The amount counts creatures of yours: "the number of creatures you control"
#: (Superior Numbers), or "N times the number of creatures tapped this way" to
#: any target, the creatures its cost tapped (Burn at the Stake). Angel's
#: Trumpet's "the number of creatures tapped this way" counts the damaged
#: player's.
YOUR_CREATURE_COUNT = "YourCreatureCount"
#: The recovered verb's own object is each [other] creature you control with no
#: further qualifier ("a +1/+1 counter on each other creature you control" —
#: Wakka): the whole team, not a tribe or a "with modular" subset.
TEAM_OBJECT = "TeamObject"
#: The recovered verb's own object is every permanent of a type on the
#: battlefield ("destroy all creatures that aren't of a type chosen this way",
#: "deal 2 damage to each white creature", "exile each permanent unless …"): a
#: sweep's object (CR 115.10), not each player, each card in a zone ("exile all
#: creature cards from …") or one combat's creatures ("each creature blocking
#: it").
EACH_PERMANENT = "EachPermanent"
#: The clause's other objects are those with the same name as the object it
#: named before ("deal 4 damage to target creature and each other creature with
#: the same name as that creature" — Homing Lightning): a rider on that one
#: object, as phase's typed ``SameNameAsParentTarget`` is (``reads.sweep_rider``),
#: never a name the card itself gives ("with the same name as ~").
SAME_NAME_AS_TARGET = "SameNameAsTarget"

#: Every mark :func:`read_clause` can put in ``subject`` (beside the type words and
#: the free-form "<kind> counter" marks).
CLAUSE_MARKS: tuple[str, ...] = (
    SELF,
    ON_SELF,
    TO_SELF,
    IMPERATIVE,
    YOURS,
    THEIRS,
    PLAYER,
    ANY_TARGET,
    TARGETED,
    TARGET_OBJECT,
    YOUR_TARGET,
    MASS,
    EACH_OBJECT,
    CARD,
    POWER_SCALED,
    MANY,
    FOR_EACH,
    OTHER_CHOOSER,
    OTHER_PLAYER,
    OWN_POWER,
    POWER_TO_CREATURE,
    TAP_ACTIVATION,
    YOUR_CREATURE_COUNT,
    TEAM_OBJECT,
    EACH_PERMANENT,
    SAME_NAME_AS_TARGET,
)


def recovered_on(unit: AbilityUnit, node: object) -> ConceptNode | None:
    """The concept the recovery stage made of ``node`` (a parked residue of
    ``unit``), or ``None``."""
    return next((c for c in unit.effects if c.node is node and c.recovered_by), None)


def done_by_another(c: ConceptNode) -> bool:
    """Whether a recovered clause is another player's to perform: it acts on
    their side (:func:`is_theirs`) and doesn't open on its own instruction — an
    imperative clause is yours, whoever else it names ("discard a card, then heist
    target opponent's library" — Impetuous Lootmonger)."""
    return is_theirs(c) and IMPERATIVE not in c.reading


def is_theirs(c: ConceptNode) -> bool:
    """Whether a recovered clause acts on another player's side: it names a
    player other than you (``OTHER_PLAYER``), an opponent's objects (``THEIRS``)
    or the opponents' side (its ``scope``). The one side read the lanes make of a
    recovered node."""
    return c.scope == "opponents" or bool({THEIRS, OTHER_PLAYER} & set(c.reading))


def exiles_your_library(c: ConceptNode) -> bool:
    """Whether a recovered clause exiles cards from the top of your own library
    (the impulse draw's exile: "exile the top X cards of your library" —
    Anzrag's Rampage; Magus of the Mind's, the library its instruction elides)
    as the ability's own instruction (``IMPERATIVE``)."""
    return (
        c.recovered_by == "exile"
        and IMPERATIVE in c.subject
        and "Library" in c.zones
        and YOURS in c.subject
        and not is_theirs(c)
    )


def is_yours(c: ConceptNode) -> bool:
    """Whether a recovered clause acts on your own side: it names your objects
    (``YOURS``) or the card itself (``SELF`` / ``ON_SELF``)."""
    return bool({YOURS, SELF, ON_SELF} & set(c.reading))


def parked_discard(unit: AbilityUnit, node: object) -> int | None:
    """The cards a discard phase left unparsed (``node``, a residue of
    ``unit``) takes from its own player's hand: the recovery stage's
    ``discard`` token (:func:`recovered_on`) with a count the clause states
    alone (``clause_grammar.parked_discard_count``, read when the tree was
    built: the node's ``discard_count``; "Draw three cards, then discard one
    of them" — Soldevi Sage, 1), where the cards are not another
    player's (:func:`is_theirs`: "discards each nonland card revealed this way"
    — Fall). ``None`` where it is no such discard or its count is no number
    the clause states alone: a discard under a condition ("discard a card
    unless …" — Oblivious Bookworm: :func:`escaped_discard`), beside an
    alternative, or of no number ("discard the rest")."""
    found = recovered_on(unit, node)
    if found is None or found.recovered_by != "discard" or is_theirs(found):
        return None
    return found.discard_count


#: How card draw reads a parked discard under an "unless" (:func:`escaped_
#: discard`): ``met`` its escape is met on every use (no discard),
#: ``declined`` the controller declines its escape (the discard happens),
#: ``condition`` its escape is a condition (the discard is the arm it does not
#: give).
EscapeRead = Literal["met", "declined", "condition"]


def escaped_discard(unit: AbilityUnit, node: object) -> tuple[int, EscapeRead] | None:
    """A discard phase parked under an "unless" (``reads.parked_unless_
    discard``) that card draw reads, where the recovery stage reads it as its
    own player's (its ``discard`` token, not :func:`is_theirs`): its count and
    how its escape reads (:data:`EscapeRead`). An escape that is an action of
    the controller's own as the ability resolves (``reads.UNLESS_DECLINED``:
    "unless you waterbend {2}" — Waterbending Lesson) is declined: the
    discard happens, read in full (the owner's G58; the coordinator's G110 as
    revised). An escape the rulings read as a condition
    (``reads.UNLESS_CONDITIONS``: "unless this spell was cast using teamwork"
    — Timeline Inquiry) is not met: the discard is the arm the shared walk
    puts it in (``reads.exclusive_arms``). A check of the object one of the
    ability's own costs gives up, of a type that cost names and of its
    controller's own choosing ("{T}, Return a land you control to its owner's
    hand: Draw a card. Then discard a card unless that land had a nonbasic
    land type." — Wonderscape Sage), is met: the controller's own pick of
    what the cost gives up (the coordinator's G110, as ``reads.met_by_own_
    pick`` reads a free choice: at its best). ``None`` for any other node and
    any other escape. The "unless" is the one the recovery stage read on the
    node when the tree was built (its ``unless_discard``)."""
    found = recovered_on(unit, node)
    if found is None or found.recovered_by != "discard" or is_theirs(found):
        return None
    read = found.unless_discard
    if read is None:
        return None
    if read.escape in UNLESS_DECLINED:
        return read.count, "declined"
    if read.escape in UNLESS_CONDITIONS:
        return read.count, "condition"
    if read.escape == "that_object" and any(
        filter_controller(flt := getattr(leaf, "filter", None), unit) == "You"
        and read.named
        in {w.lower() for w in list_field(flt, "type_filters") if isinstance(w, str)}
        for c in unit.costs
        for leaf in iter_cost_leaves(c.node)
    ):
        return read.count, "met"
    return None


_TYPE_WORDS: dict[str, str] = {
    w.lower(): w
    for w in (
        "Creature",
        "Artifact",
        "Enchantment",
        "Land",
        "Planeswalker",
        "Permanent",
        "Battle",
        "Instant",
        "Sorcery",
        "Aura",
        "Equipment",
        "Treasure",
        "Food",
        "Clue",
        "Blood",
        "Powerstone",
        "Mount",
        "Vehicle",
    )
}
_TYPE_RX = re.compile(
    r"(?<!non)(?<!non-)\b(" + "|".join(_TYPE_WORDS) + r")s?\b", re.IGNORECASE
)
# A created token's own type words (:attr:`TokenRule.token_types`): the artifact
# token subtypes beside the type words, each before "token(s)" in its sentence.
_TOKEN_TYPE_WORDS: dict[str, str] = {
    **_TYPE_WORDS,
    **{s.lower(): s.capitalize() for s in ARTIFACT_TOKEN_SUBTYPES},
}
_TOKEN_TYPE_RX = re.compile(
    r"(?<!non)(?<!non-)\b("
    + "|".join(sorted(_TOKEN_TYPE_WORDS, key=len, reverse=True))
    + r")s?\b(?=[^.]*\btokens?\b)",
    re.IGNORECASE,
)


@functools.cache
def _row_rx(pattern: str) -> re.Pattern[str]:
    """A row's own pattern (:attr:`TokenRule.other_player`), compiled once."""
    return re.compile(pattern, re.IGNORECASE)


# The verbs and prepositions that take the card as their object.
_SELF_WORDS = (
    r"(?:~(?![\w'])|this (?:card|creature|permanent|artifact|enchantment)\b(?!')"
    r"|itself\b)"
)
_SELF_NAMED_RX = re.compile(
    r"\b(?:return|put|cast|exile|sacrifice|copy of)\s+" + _SELF_WORDS, re.IGNORECASE
)
_TO_SELF_RX = re.compile(r"\bdealt to\s+" + _SELF_WORDS, re.IGNORECASE)
# Counters the card itself gets (``ON_SELF``), each form its own read:
# A counted amount may sit between the counters and the card ("put a number of
# +1/+1 counters equal to that artifact's mana value on ~" — Joven and Chandler).
_COUNTERS_PUT_ON_SELF_RX = re.compile(
    r"\bput\b[^.]*?\bcounters?(?:\s+equal to\b[^.]*?)?\s+on\s+" + _SELF_WORDS,
    re.IGNORECASE,
)
# "~ enters with X +1/+1 counters on it" (Apocalypse Hydra), "~ escapes with …"
# (CR 702.138c): a counter the named card enters with, a clause phase parks as
# an ``enters_with_clause`` residue.
_SELF_ENTERS_WITH_COUNTERS_RX = re.compile(
    _SELF_WORDS
    + r"\s+(?:enters|escapes)(?: the battlefield)? with\b[^.]*?\bcounters?\b",
    re.IGNORECASE,
)
# A bare "it" enters with counters as the card only after "As ~ enters" (in the
# clause, or as the sentence the split clause opens with: "It enters with …" —
# Neverwinter Hydra). Jade Orb of Dragonkind's "cast a Dragon creature spell, it
# enters with …" and The First Tyrannic War's "If its mana cost contains {X}, it
# enters with …" are other objects.
_IT_ENTERS_WITH_COUNTERS_RX = re.compile(
    r"(?:\bas\s+"
    + _SELF_WORDS
    + r"\s+enters\b.*?\bit|^(?-i:It))\s+enters(?: the battlefield)? with\b"
    + r"[^.]*?\bcounters?\b",
    re.IGNORECASE,
)
_ON_SELF_RXS = (
    _COUNTERS_PUT_ON_SELF_RX,
    _SELF_ENTERS_WITH_COUNTERS_RX,
    _IT_ENTERS_WITH_COUNTERS_RX,
)
# "it" after a verb ("return it", "a copy of it"), never "on it": a counter "on
# it" refers back to whatever the clause just named.
_BACKREF_RX = re.compile(
    r"\b(?:return|put|cast|exile|sacrifice|copy of)\s+(?:it|them)\b", re.IGNORECASE
)
_IMPERATIVE_PEEL = re.compile(
    r"^(?:then )?(?:if [^,]*, )?(?:you (?:may )?)?", re.IGNORECASE
)
_YOURS_RX = re.compile(
    r"\byou control\b|\byour (?:graveyard|hand|library)\b|\byou own\b", re.IGNORECASE
)
_THEIRS_RX = re.compile(
    r"\b(?:an|each|target) opponent controls\b|\byou don't control\b"
    r"|\bopponents?'s? (?:graveyards?|hands?|librar(?:y|ies))\b",
    re.IGNORECASE,
)
_PLAYER_RECIPIENT_RX = re.compile(
    r"\bto (?:you|its controller|that creature's controller|defending player"
    r"|each (?:opponent|player)|th(?:at|e) player|target (?:player|opponent))\b",
    re.IGNORECASE,
)
_COUNTER_KIND_RX = re.compile(r"(\+1/\+1|-1/-1|[a-z]+) counters?\b", re.IGNORECASE)
_POWER_RX = re.compile(
    r"\bequal to (?:its|his|her|that creature's|~'s|the) power\b", re.IGNORECASE
)
_MANY_RX = re.compile(
    r"\b(?:two|three|four|five|six|seven|x) (?:or more )?cards\b|\bthat many\b"
    r"|\bcards equal to\b",
    re.IGNORECASE,
)
_FOR_EACH_RX = re.compile(r"\bfor each\b|\bequal to the number of\b", re.IGNORECASE)
# A doer's own power ("deals damage equal to its power"), plain or doubled
# ("equal to TWICE its power" — Polliwallop): the ``OWN_POWER`` mark, and the
# typed power-damage read's own confirm (``lanes.triggers_damage``).
OWN_POWER_RX = re.compile(
    r"(?:deals damage (?:to itself )?equal to (?:twice |\w+ times )?its power"
    r"|to itself equal to its power)",
    re.IGNORECASE,
)
# Power dealt to a creature ("power to target creature" — Lie in Wait, Dead
# Reckoning): the ``POWER_TO_CREATURE`` mark, and the typed read's recipient
# confirm.
POWER_TO_CREATURE_RX = re.compile(
    r"power to (?:target|another target|that) creature\b", re.IGNORECASE
)
_TAP_ACTIVATION_RX = re.compile(
    r"\{t\}[^\":]*:[^\"]*\bdamage equal to (?:its|his|her|~'s) power\b",
    re.IGNORECASE,
)
_YOUR_CREATURE_COUNT_RX = re.compile(
    r"\bnumber of creatures you control\b"
    r"|\bany target equal to \w+ times the number of creatures tapped this way\b",
    re.IGNORECASE,
)
# The ``EACH_PERMANENT`` object after the row's verb: "each" / "all", up to three
# qualifiers ("white", "non-Clown", "nonland"), then a battlefield permanent type,
# or a run of them ("artifact and enchantment", "artifact creature"), never a
# card in a zone, a player, a choice "of" a set or one combat's creatures.
_BASIC_LAND_TYPE = r"(?:plains|islands?|swamps?|mountains?|forests?)"
_PERMANENT_TYPE = (
    r"(?:creatures?|artifacts?|enchantments?|planeswalkers?|permanents?|battles?"
    rf"|lands?|{_BASIC_LAND_TYPE})"
)
# A basic land type (CR 205.3i: "Forest, Island, Mountain, Plains, and Swamp
# are the basic land types").
_BASIC_LAND_TYPE_RX = re.compile(
    rf"(?<!non)(?<!non-)\b{_BASIC_LAND_TYPE}\b", re.IGNORECASE
)
# Where a clause stops naming its object and starts counting.
_COUNT_PHRASE_RX = re.compile(
    r"\b(?:where|for each|equal to|the number of)\b", re.IGNORECASE
)


def _names_a_land_type(text: str) -> bool:
    """Whether a clause's object is named by a basic land type, which names a
    land: "destroy all Plains that weren't chosen this way" (Raiding Party),
    "sacrifice any number of untapped Forests" (Wood Elemental) — never a count
    after it ("…, where X is the number of Plains you control", Quarry
    Colossus)."""
    named = _BASIC_LAND_TYPE_RX.search(text)
    if named is None:
        return False
    counted = _COUNT_PHRASE_RX.search(text)
    return counted is None or named.start() < counted.start()


_EACH_PERMANENT_OBJECT = (
    r"(?:each|all)\s+"
    r"(?:(?!(?:opponents?|players?|of|target|cards?|attacking|blocking)\b)"
    r"[\w'/+-]+\s+){0,3}?"
    rf"{_PERMANENT_TYPE}(?:(?:\s*,\s*|\s+)(?:(?:and|or)\s+)?{_PERMANENT_TYPE})*+\b"
    r"(?!\s+(?:cards?|blocking|blocked|attacking)\b)"
)
# "with the same name as that creature": the object an earlier part of the
# clause named (``SAME_NAME_AS_TARGET``).
_SAME_NAME_AS_TARGET_RX = re.compile(r"\bwith the same name as that\b", re.IGNORECASE)
# An "each" that spreads one verb over the clause's targets, not a mass object
# (CR 115.1: the targets are chosen objects): "to each of up to X target
# creatures" (Nahiri's Wrath), "Two target creatures your team controls each deal
# damage" (Combo Attack). The first drops "each of", the second the subject's
# "each" before its verb.
_EACH_OF_TARGETS_RX = re.compile(
    r"\beach of (?=(?:up to \w+ )?(?:[\w/]+ )?targets?\b)", re.IGNORECASE
)
_TARGETS_EACH_RX = re.compile(
    r"(\btargets?\b[^.;]*?\s)each\s+(?=(?:deals?|gets?|gains?|fights?)\b)",
    re.IGNORECASE,
)


def _each_over_targets_dropped(text: str) -> str:
    """``text`` with every "each" that spreads a verb over the clause's targets
    taken out (:data:`_EACH_OF_TARGETS_RX`, :data:`_TARGETS_EACH_RX`), so the
    marks of a mass object read only an "each" that names one."""
    return _TARGETS_EACH_RX.sub(r"\1", _EACH_OF_TARGETS_RX.sub("", text))


# A player and their board as one object: "deal 2 damage to target player and
# each creature that player controls" (Chandra's Flame Wave, Mob Verdict; Flame
# Wave's "that player or that planeswalker's controller controls") — the second
# recipient is a swept board too.
_PLAYERS_BOARD_TOO_RX = re.compile(
    r"\band\s+"
    + _EACH_PERMANENT_OBJECT
    + r"\s+(?:that player(?: or that planeswalker's controller)?|they) controls?\b",
    re.IGNORECASE,
)
# "choose an opponent [at random]" names a player for a later instruction, not
# the side the clause acts on ("mill a card and choose an opponent at random" —
# Ursine Monstrosity's own mill).
_OPPONENT_SIDE_RX = re.compile(
    r"(?<!choose )\b(?:each|an|target) opponent\b(?! controls)"
    r"|\bdefending player\b(?!'s choice)"
    r"|\bopponent gains control\b",
    re.IGNORECASE,
)
_OTHER_CHOOSER_RX = re.compile(
    r"\bof (?:defending player|an opponent|target opponent|that player)'s choice\b",
    re.IGNORECASE,
)
# Not a count's "for each player" ("draw a card for each player who was dealt
# combat damage" — Vivien's Stampede: you draw).
_EACH_PLAYER_RX = re.compile(r"(?<!for )\beach player\b", re.IGNORECASE)
_ZONE_RX = {
    "Graveyard": re.compile(r"\bgraveyards?\b", re.IGNORECASE),
    "Hand": re.compile(r"\bhands?\b", re.IGNORECASE),
    "Library": re.compile(r"\blibrar(?:y|ies)\b", re.IGNORECASE),
    # The exile zone itself, not a linked pile ("cards exiled with ~", CR 607.2a).
    "Exile": re.compile(r"\b(?:in|from|into) exile\b", re.IGNORECASE),
}


# The player a clause's verb belongs to, at the end of the words before it: the
# verb's own subject, or the subject of the verb it is joined to by one "and"
# with no other subject between ("Target player reveals their hand and discards
# all nonland cards" — Amnesia, parked as "discard all nonland cards").
_PEELED_SUBJECT_RX = re.compile(
    r"\b(target player|target opponent|that player|each opponent|each player"
    r"|defending player|its controller|they)\s+\w+"
    r"(?:(?:\s+(?!(?:you|they|it|and)\b)[\w']+)+?\s+and\s+\w+)?\s*$",
    re.IGNORECASE,
)


_CLAUSE_BREAK_RX = re.compile(r"[.;:,]")


def _peeled_subject(text: str, unit: AbilityUnit | None) -> str:
    """The player phase peeled off a parked clause, read back from the unit's own
    description ("discard a card for each creature it devoured" in "When ~ enters,
    target player discards a card for each creature it devoured" — Tar Fiend: phase
    parks such a clause with its subject cut), or ``""``. "They" names a
    player an earlier clause did ("that player")."""
    desc = getattr(getattr(unit, "node", None), "description", None)
    rest = text.partition(" ")[2]
    if not isinstance(desc, str) or not rest:
        return ""
    at = desc.lower().find(rest[:40].lower())
    if at <= 0:
        return ""
    before = _CLAUSE_BREAK_RX.split(desc[:at])[-1]
    m = _PEELED_SUBJECT_RX.search(before)
    if m is None:
        return ""
    who = m.group(1).lower()
    return "that player" if who == "they" else who


def _after_anothers_revealed_hand(unit: AbilityUnit | None) -> bool:
    """Whether the unit has another player reveal their hand: a "discard …" it
    parks with no subject is that player's ("Target opponent reveals their hand
    and discards all multicolored cards" — Shatter Assumptions, a mode whose
    own text the unit doesn't carry for :func:`_peeled_subject`)."""
    return unit is not None and any(
        tag_of(c.node) == "RevealHand"
        and discard_recipient_scope(c.node) == "opponents"
        for c in walk_effect_chain(unit.node)
    )


def _it_names_self(unit: AbilityUnit) -> bool:
    """Whether "it" in the unit's clause starts out as the card: a trigger or
    replacement watching the card itself, a step trigger watching nothing (Pyre
    Zombie's upkeep), or a unit working from the card's graveyard. Not an
    activated ability, whose clause names its own object first ("search the other
    pile for a card, put it into your hand" — Phyrexian Portal)."""
    if "Graveyard" in unit_zones(unit):
        return True
    if unit.origin not in ("trigger", "replacement"):
        return False
    watched = tag_of(getattr(unit.node, "valid_card", None)) or tag_of(
        getattr(unit.node, "valid_source", None)
    )
    return watched == "SelfRef" or (watched is None and unit.trigger_event == "phase")


def _opens_imperatively(text: str) -> bool:
    """Whether ``text`` opens on its instruction or on "you" (the ``IMPERATIVE``
    mark)."""
    peeled = _IMPERATIVE_PEEL.match(text)
    return bool(_VERB_PRESENT.match(text, peeled.end() if peeled else 0))


_NO_RULE = TokenRule(concept="", category="")


def read_clause(
    raw: str, unit: AbilityUnit | None = None, rule: TokenRule = _NO_RULE
) -> tuple[str | None, tuple[str, ...], tuple[str, ...]]:
    """``(scope, subject, zones)`` the seam decorates a recovered node with (see
    the marks above); ``scope`` is ``None`` when the clause names no side. The
    row's own reads (:class:`TokenRule`): ``object_verb`` anchors the
    object-bound marks, ``other_player`` names another player, ``token_types``
    reads a token's own types."""
    text = raw or ""
    if peeled := _peeled_subject(text, unit):
        text = f"{peeled} {text}"
    object_verb, other_player = rule.object_verb, rule.other_player
    subject: list[str] = []
    words, type_rx = (
        (_TOKEN_TYPE_WORDS, _TOKEN_TYPE_RX)
        if rule.token_types
        else (_TYPE_WORDS, _TYPE_RX)
    )
    for m in type_rx.finditer(text):
        word = words[m.group(1).lower()]
        if word not in subject:
            subject.append(word)
    if "Land" not in subject and _names_a_land_type(text):
        subject.append("Land")
    if re.search(r"\bcards?\b", text, re.IGNORECASE):
        subject.append(CARD)
    if _SELF_NAMED_RX.search(text) or (
        unit is not None and _it_names_self(unit) and _BACKREF_RX.search(text)
    ):
        subject.append(SELF)
    if any(rx.search(text) for rx in _ON_SELF_RXS):
        subject.append(ON_SELF)
    if _TO_SELF_RX.search(text):
        subject.append(TO_SELF)
    if _opens_imperatively(text):
        subject.append(IMPERATIVE)
    for mark, rx in (
        (YOURS, _YOURS_RX),
        (THEIRS, _THEIRS_RX),
        (PLAYER, _PLAYER_RECIPIENT_RX),
        (POWER_SCALED, _POWER_RX),
        (MANY, _MANY_RX),
        (FOR_EACH, _FOR_EACH_RX),
        (OTHER_CHOOSER, _OTHER_CHOOSER_RX),
        (OWN_POWER, OWN_POWER_RX),
        (POWER_TO_CREATURE, POWER_TO_CREATURE_RX),
        (TAP_ACTIVATION, _TAP_ACTIVATION_RX),
        (YOUR_CREATURE_COUNT, _YOUR_CREATURE_COUNT_RX),
    ):
        if rx.search(text):
            subject.append(mark)
    if re.search(r"\bany (?:other )?target\b", text, re.IGNORECASE):
        subject.append(ANY_TARGET)
    if re.search(r"\btarget\b", text, re.IGNORECASE):
        subject.append(TARGETED)
    # an "each" that spreads one verb over the clause's targets names no mass
    # object: the targets are the objects (:func:`_each_over_targets_dropped`)
    spread = _each_over_targets_dropped(text)
    if re.search(r"\b(?:each|all)\b", spread, re.IGNORECASE):
        subject.append(MASS)
    if _SAME_NAME_AS_TARGET_RX.search(text):
        subject.append(SAME_NAME_AS_TARGET)
    if object_verb:
        head = rf"\b(?:{object_verb})\s+"
        target = (
            head + r"(?:up to \w+ )?(?:another |other )?(?:any (?:other )?)?target\b"
        )
        if re.search(target, spread, re.IGNORECASE):
            subject.append(TARGET_OBJECT)
        if re.search(target + r" (?:\w+ ){1,2}you control\b", spread, re.IGNORECASE):
            subject.append(YOUR_TARGET)
        if re.search(head + r"(?:each|all)\b", spread, re.IGNORECASE):
            subject.append(EACH_OBJECT)
        if re.search(head + _EACH_PERMANENT_OBJECT, spread, re.IGNORECASE) or (
            _PLAYERS_BOARD_TOO_RX.search(spread)
        ):
            subject.append(EACH_PERMANENT)
        if re.search(
            head + r"each (?:other )?creature you control\s*(?:$|[.,;])",
            spread,
            re.IGNORECASE,
        ):
            subject.append(TEAM_OBJECT)
    if other_player and (
        _row_rx(other_player).search(text)
        or (rule.concept == "discard" and _after_anothers_revealed_hand(unit))
    ):
        subject.append(OTHER_PLAYER)
    for m in _COUNTER_KIND_RX.finditer(text):
        kind = f"{m.group(1).lower()} counter"
        if kind not in subject:
            subject.append(kind)
    zones = tuple(z for z, rx in _ZONE_RX.items() if rx.search(text))
    scope = None
    if _OPPONENT_SIDE_RX.search(text):
        scope = "opponents"
    elif _EACH_PLAYER_RX.search(text):
        scope = "each"
    return scope, tuple(subject), zones


def _recover(
    c: ConceptNode,
    table: dict[str, TokenRule],
    unit: AbilityUnit | None = None,
    text: str | None = None,
) -> ConceptNode | None:
    """Recover one concept-node, or ``None`` if it is not a recovery candidate
    or its grammar token is not in ``table``. ``text`` is the clause as read
    (``c.raw`` by default; :func:`recover_concepts` reads the card's own name
    as "~")."""
    if not _is_candidate(c):
        return None
    raw = c.raw if text is None else text
    if not raw:
        return None
    if parked_prevention(c.node) and _PREVENT_RX.search(raw):
        # A prevention phase parks whole (``reads.PARKED_PREVENTION_RESIDUES``):
        # its clause's reading, read once here — whose damage it prevents
        # (:data:`TO_SELF`: the card's own). A later instruction of the same
        # residue ("… and create that many 1/1 colorless Spirit creature
        # tokens" — Sekki, Seasons' Guide) recovers as its own verb.
        _scope, subject, _zones = read_clause(raw, unit)
        return replace(c, recovered_by=PARKED_PREVENTION, subject=subject)
    # A clause opening on a replacement idiom reads as the idiom over its own
    # sentence (the verb inside it names the replaced event); any other clause
    # reads its verb without the idiom sentences, each a later instruction
    # (:func:`_later_clauses`).
    token, raw = _replacement_reading(raw)
    if token is None and class_cost_reduction(raw):
        # a cost reduction for a class of spells, never the cast permission the
        # verb scan reads in "spells you cast from exile" (Commander Liara
        # Portyr): no token of the table
        return None
    token = token or parse_clause(raw) or scan_clause(raw) or static_token(raw)
    if token is None or token not in table:
        return None
    # roll_die's grammar token is a broad "roll(s)" verb match that ALSO
    # matches a die-roll REFERENCE — a replacement's "would roll ...,
    # instead roll ..." modifier (Pixie Guide) or an "after/whenever you
    # roll ..." payoff timing clause (Xenosquirrels) — not an instruction
    # to roll (CR 706's dice_makers DOER). ``_DICE_TRIG`` is the OLD-IR's
    # own doer/payoff discriminator for this exact ambiguity
    # (project._narrow_mechanic_refs's "doer loop" reroutes a matching
    # cat=='roll_die' raw to dice_matters, never dice_makers); reused
    # verbatim so the crosswalk draws the identical line rather than
    # widening a reference-only card into a maker.
    if token == "roll_die" and _DICE_TRIG.search(raw):
        return None
    if token == "seek" and not _opens_imperatively(raw):
        # another player seeks ("Its controller seeks a creature card" — Obscura
        # Polymorphist: the exiled creature's controller), no seek of yours
        return None
    # "draw"'s grammar token also matches two NON-draw senses (the exact
    # trap that got a first attempt at this row trimmed): the game-result
    # noun ("The game is a draw" — Divine Intervention, Celestial
    # Convergence) and the turn-structure timing reference ("during their
    # draw step" — Elfhame Sanctuary, Well of Knowledge). Neither is a
    # CR 121.1 card draw; reject at the seam so no lane ever sees them.
    if token == "draw" and _NON_DRAW_SENSE.search(raw):
        return None
    # "damage"'s grammar token also matches a face-up-replacement LIST sense
    # and a granted-ability's quoted combat-damage CONDITION — neither is a
    # CR 120.1 direct-damage effect (see ``_NON_DAMAGE_SENSE``'s docstring).
    if token == "damage" and _NON_DAMAGE_SENSE.search(raw):
        return None
    if token == "place_counter" and _NON_PLACE_COUNTER_SENSE.search(raw):
        return None
    rule = table[token]
    if not rule.in_replacements and _REPLACEMENT_SENSE.search(raw):
        return None
    if not rule.reads_clause:
        return replace(
            c,
            concept=rule.concept,
            category=rule.category,
            zones=rule.zones or c.zones,
            recovered_by=token,
        )
    scope, subject, zones = read_clause(raw, unit, rule)
    if rule.into_clause:
        reading = {"clause": subject, "zones": rule.zones or c.zones}
    else:
        reading = {
            "scope": scope or c.scope,
            "subject": subject or c.subject,
            "zones": tuple(dict.fromkeys((*rule.zones, *zones))) or c.zones,
        }
    return replace(
        c,
        concept=rule.concept,
        category=rule.category,
        recovered_by=token,
        **reading,
    )


def _replacement_reading(raw: str) -> tuple[str | None, str]:
    """``(token, text)``: the replacement idiom ``raw`` opens on and that idiom's
    own sentence (:func:`~mtg_utils._card_ir.clause_grammar.replacement_token`),
    else ``None`` and ``raw`` without the idiom sentences it carries later ("Draw
    a card. All damage that would be dealt to you … instead" reads "Draw a
    card.")."""
    spans = replacement_sentences(raw)
    if not spans:
        return None, raw
    opening = replacement_token(raw)
    if opening is not None:
        return opening, raw[: spans[0][1]]
    return None, _without_spans(raw, spans)


def _without_spans(text: str, spans: list[tuple[int, int, str]]) -> str:
    """``text`` with each ``(start, end, _)`` span cut out."""
    kept, at = [], 0
    for start, end, _token in spans:
        kept.append(text[at:start])
        at = end
    kept.append(text[at:])
    return "".join(kept).strip()


def _parks_trigger_condition(unit: AbilityUnit | None, c: ConceptNode) -> bool:
    """Whether a residue is the rest of its trigger's own condition, not an
    instruction: phase's description of the trigger reads "Whenever you <verb>,
    <the residue>, <the effect>", the residue a list of alternative actions
    ("Whenever you discover, investigate, scry, surveil, or seek one or more
    cards, ~ deals 2 damage …" — Val, Marooned Surveyor's ``Discover`` trigger
    parks "investigate, scry, surveil, or seek one or more cards" at the head
    of its effects). An instruction list after the head joins with "and" /
    "then" ("When ~ enters, conjure cards named Urza's Mine, …, and Urza's Tower
    into your library, then shuffle" — Urza's Construction Drone)."""
    if unit is None or unit.origin != "trigger" or not _is_candidate(c) or not c.raw:
        return False
    if not re.search(r"\bor\b", c.raw, re.IGNORECASE):
        return False
    desc = getattr(unit.node, "description", None)
    if not isinstance(desc, str):
        return False
    head = re.match(
        r"(?:when|whenever) you \w+,\s*" + re.escape(c.raw) + r"\s*,",
        desc,
        re.IGNORECASE,
    )
    return head is not None


def _is_candidate(c: ConceptNode) -> bool:
    """A residue the stage may read: an undecorated ``Unimplemented`` node."""
    return (
        c.concept == OTHER and not c.recovered_by and tag_of(c.node) == "Unimplemented"
    )


# Where a compound clause's later instruction can start: after a sentence break
# or an activation cost's colon inside a quoted grant ("Sacrifice ~: ~ deals 2
# damage to any target"), or at "and" / "then" — where the instruction before
# opens on its verb or on "you" (a shared subject: "sacrifice it and draw two
# cards"; never "Their controller chooses and sacrifices one of them", whose
# second verb is that player's), or a new "you" follows ("you lose 1 life and
# you draw an additional card"). A leading "you" is the instruction's own
# subject.
_CONJUNCTION_RX = re.compile(r",?\s+(?:and|then)\s+", re.IGNORECASE)
# A bare comma of a serial list of instructions ("sacrifice it, put a +1/+1
# counter on enchanted creature, and that creature gains flying" — Cocoon): a
# break only where the item before it opens on a verb and the sentence closes
# the list with ", and" / ", then".
_SERIAL_COMMA_RX = re.compile(r",\s+(?!(?:and|then|or)\b)", re.IGNORECASE)
_SERIAL_CLOSE_RX = re.compile(r",\s+(?:and|then)\s+", re.IGNORECASE)
# The words an item of such a list opens on when it names its own doer or
# object first, not the verb.
_LIST_SUBJECT_RX = re.compile(
    r"^(?:you|they|he|she|it|its|their|that|those|this|each|target|an?|the|if)\b",
    re.IGNORECASE,
)
_YOU_SUBJECT_RX = re.compile(r"^you\s+", re.IGNORECASE)


# A verb in its third-person form after "and" has the earlier clause's subject,
# never "you" ("choose and sacrifices one of those creatures" — Retribution's
# "That player", a subject phase's residue cuts off).
def _third_person_verb(part: str) -> bool:
    """Whether ``part`` opens on a verb in its third-person form ("sacrifices",
    "discards"); no verb the grammar reads ends in "s" in its base form."""
    m = _VERB_PRESENT.match(part)
    return m is not None and m.group(0).lower().endswith("s")


# What a back-reference "it" can name before a later part, other than the card
# itself: a card found, revealed, made or targeted earlier in the clause.
_OTHER_OBJECT_RX = re.compile(
    r"\b(?:reveals?|look(?:s)? at|search(?:es)?|seeks?|choose|chooses|creates?"
    r"|targets?|exiles?|draws?|mills?|discards?|cards?)\b",
    re.IGNORECASE,
)
# phase's own annotation of an unless clause it couldn't attach ("… (unless: you
# sacrifice it)"), not an instruction of the clause.
_UNLESS_NOTE_RX = re.compile(r"\s*\(unless:[^)]*\)?\s*$", re.IGNORECASE)
_SELF_WORDS_RX = re.compile(_SELF_WORDS, re.IGNORECASE)


def _later_clauses(raw: str, table: dict[str, TokenRule]) -> list[tuple[int, str]]:
    """The compound clause's instructions after its first, as ``(start, part)``,
    each from where its
    verb starts to where the next begins: Lord Skitter's Blessing's "you lose 1
    life and you draw an additional card" → "draw an additional card";
    Darigaaz Reincarnated's "… remove an egg counter from it. Then if this card
    has no egg counters on it, return it to the battlefield" → the return. A
    part counts only when the grammar reads an allowlisted verb at its start;
    a replacement clause ("would … instead") has no later instruction. A sentence
    carrying a replacement idiom (``clause_grammar.REPLACEMENT_TOKENS``) is one
    later instruction whole, never split, and no bar to the others."""
    text = _UNLESS_NOTE_RX.sub("", raw)
    idioms = replacement_sentences(text)
    if _REPLACEMENT_SENSE.search(_without_spans(text, idioms)):
        return []
    sentence_ends = [m.start() for m in SENTENCE_BREAK_RX.finditer(text)]
    breaks = sorted(
        b
        for b in (
            *((m.start(), m.end(), False) for m in SENTENCE_BREAK_RX.finditer(text)),
            *((m.start(), m.end(), True) for m in _CONJUNCTION_RX.finditer(text)),
            *(
                (m.start(), m.end(), None)
                for m in _SERIAL_COMMA_RX.finditer(text)
                if _SERIAL_CLOSE_RX.search(
                    text,
                    m.end(),
                    next((e for e in sentence_ends if e > m.start()), len(text)),
                )
            ),
        )
        # inside an idiom sentence, short of the period that ends it
        if not any(a <= b[0] < z - 1 for a, z, _token in idioms)
    )
    starts: list[int] = []
    segment = 0
    item = 0
    for start, end, conjunction in breaks:
        part = text[end:]
        if conjunction is None:
            # a serial comma: the list's next instruction, where it and the item
            # before it are both bare imperatives ("sacrifice it, put a +1/+1
            # counter on …"); "If you can't, sacrifice it" opens no list, and a
            # list whose items name their own players ("they lose 2 life, you
            # draw a card" — Doom Foretold) is left as it was
            before = text[item:start].strip()
            if (
                not _LIST_SUBJECT_RX.match(before)
                and not _LIST_SUBJECT_RX.match(part)
                and parse_clause(before)
                and (parse_clause(part) or "") in table
            ):
                starts.append(end)
            item = end
            continue
        item = end
        peeled = _YOU_SUBJECT_RX.sub("", part)
        shares_subject = _opens_imperatively(
            text[segment:start]
        ) and not _third_person_verb(part)
        if conjunction and peeled == part and not shares_subject:
            continue
        if (replacement_token(peeled) or parse_clause(peeled) or "") in table:
            starts.append(end + len(part) - len(peeled))
        if not conjunction:
            segment = end
    ends = [*starts[1:], len(text)]
    return [(a, text[a:b].rstrip(' .,"')) for a, b in zip(starts, ends, strict=False)]


def _with_parked_facts(
    c: ConceptNode, unit: AbilityUnit | None, table: dict[str, TokenRule]
) -> ConceptNode:
    """``c``, a node the stage recovered, with what the links read of its
    clause, read here once from its own ``raw`` so that no link reads the
    clause's text (ADR-0070, "link code reads the tree, never a clause's
    text"; the ``ConceptNode`` fields ``opens_on_event`` to ``bare_reading``):
    whether it opens on a trigger event of its own, the fixed damage it
    states, a ``discard`` node's stated count and its "unless", and the bare
    reading a :attr:`TokenRule.bare_reading` row keeps, read in ``unit``."""
    raw = c.raw or ""
    discard = c.recovered_by == "discard"
    rule = table.get(c.recovered_by)
    return replace(
        c,
        opens_on_event=opens_on_an_event(raw),
        stated_damage=stated_damage(raw),
        discard_count=parked_discard_count(raw) if discard else None,
        unless_discard=parked_unless_discard(c.node) if discard else None,
        bare_reading=read_clause(raw, unit)[1]
        if rule is not None and rule.bare_reading
        else (),
    )


def recover_concepts(
    concepts: tuple[ConceptNode, ...],
    unit: AbilityUnit | None = None,
    table: dict[str, TokenRule] | None = None,
    self_name: str = "",
    *,
    described_by: AbilityUnit | None = None,
) -> tuple[ConceptNode, ...]:
    """``concepts`` with each recoverable residue re-decorated, followed by one
    recovered node per later instruction of its clause (:func:`_later_clauses`),
    each on the SAME ``.node`` with its own part as ``raw`` — a key a clause's
    second verb carries ("… and you draw an additional card") reads like the
    first's. ``self_name`` (the card's name) is read as "~": a granted ability's
    quote names its granter ("Return Razor Boomerang to its owner's hand"). A
    ``where_x_binding`` residue whose own text names no verb reads its binding's
    sentence (:func:`_recover_binding_sentence`), found in the description of
    ``described_by`` (``unit`` by default; a granted body has no unit of its
    own, and its sentence is in its granter's — Starfleet Communicator's
    "Equipped creature has 'Whenever ~ attacks, draw X cards, …'"). Returns
    ``concepts`` itself when nothing recovers."""
    if not any(_is_candidate(c) for c in concepts):
        return concepts
    table = ALLOWLIST if table is None else table
    out: list[ConceptNode] = []
    changed = False
    # a second pass over a recovered tuple adds no instruction twice
    present = {(id(c.node), c.recovered_by, c.raw) for c in concepts}
    for c in concepts:
        if _parks_trigger_condition(unit, c):
            out.append(c)
            continue
        text = c.raw.replace(self_name, "~") if self_name and c.raw else c.raw
        first = _recover(c, table, unit, text) or _recover_binding_sentence(
            c, table, unit, described_by or unit, concepts
        )
        out.append(_with_parked_facts(first, unit, table) if first else c)
        changed |= first is not None
        if not text or (first is None and not _is_candidate(c)):
            continue
        for start, part in _later_clauses(text, table):
            # "it" names the card where the part itself names it ("Then if this
            # card has no egg counters on it, return it …") or nothing earlier
            # could be "it" ("put a velocity counter on it. Then …, sacrifice
            # it"); never what an earlier part found ("reveal a permanent card
            # … and put it into your hand" — Sandstalker Moloch).
            part_unit = (
                unit
                if _SELF_WORDS_RX.search(part)
                or not _OTHER_OBJECT_RX.search(text, 0, start)
                else None
            )
            later = _recover(replace(c, raw=part), table, part_unit)
            if (
                later is not None
                and (id(c.node), later.recovered_by, part) not in present
            ):
                out.append(_with_parked_facts(later, unit, table))
                changed = True
    return tuple(out) if changed else concepts


def residue_body_keywords(raw: str, *, made_only: bool = False) -> tuple[str, ...]:
    """The keywords a residue's clause puts on a body of yours, sentence by
    sentence (``clause_grammar.keyword_grants`` with its token, animation and
    counter reads): a grant ("it gains flying until end of turn"), a token's
    ("create X 1/1 black Faerie Rogue creature tokens with flying"), a keyword
    counter placed ("put a flying counter on it"). A sentence acting on another
    player's side — an opponent's creatures (``THEIRS``), a token another player
    creates (``make_token``'s ``OTHER_PLAYER``, CR 111.2) — puts none on yours.
    ``made_only`` reads only the bodies the clause makes (a token's, an
    animation's), never a grant or a counter."""
    out: set[str] = set()
    for sentence in _SENTENCE_RX.findall(raw):
        kws = keyword_grants(
            sentence,
            quoted=True,
            creature_with="stated",
            tokens=True,
            counters=not made_only,
            grants=not made_only,
        )
        if not kws:
            continue
        _scope, marks, _zones = read_clause(sentence, None, ALLOWLIST["make_token"])
        if THEIRS in marks or OTHER_PLAYER in marks:
            continue
        out |= kws
    return tuple(sorted(out))


_PUMP_TAGS = frozenset({"Pump", "PumpAll"})


def _unit_typed_keywords(unit: AbilityUnit) -> set[str]:
    """The keywords ``unit`` types: an ``AddKeyword`` and a keyword counter
    placed (``reads.keyword_subject`` spelling)."""
    out = {
        keyword_subject(mod_keyword_name(m) or "")
        for _sdef, m in iter_mod_sites(unit.node, deep=True)
        if tag_of(m) == "AddKeyword"
    }
    out.update(
        counter_keyword(counter_kind(n))
        for n in unit.iter_typed()
        if tag_of(n) in ("PutCounter", "PutCounterAll")
    )
    out.discard("")
    return out


def _partly_read_grant(
    unit: AbilityUnit, concepts: tuple[ConceptNode, ...]
) -> tuple[str, ...]:
    """The keywords an ability's own description grants that phase read only
    part of: a pump that keeps its +X/+X and drops the grant beside it ("creatures
    you control gain trample and get +1/+1 for each basic land type" as a bare
    ``PumpAll`` — Tromp the Domains), or a grant whose other keywords it drops —
    an "Otherwise, it gains first strike" branch (Stolen Vitality), a "The same
    is true for first strike, double strike, …" list after the one keyword it
    reads (Indominus Rex, Alpha's flying counter; Priest of Possibility). None
    when the ability acts on an opponent's creatures."""
    desc = getattr(unit.node, "description", None)
    if not isinstance(desc, str) or not desc:
        return ()
    said = keyword_grants(desc, counters=True)
    if not said:
        return ()
    typed = _unit_typed_keywords(unit)
    typed.update(k for c in concepts for k in c.body_keywords)
    missing = said - typed
    pump = any(tag_of(c.node) in _PUMP_TAGS for c in concepts)
    if not missing or not (pump or said & typed) or THEIRS in read_clause(desc)[1]:
        return ()
    return tuple(sorted(missing))


def _with_body_keywords(
    concepts: tuple[ConceptNode, ...], self_name: str, unit: AbilityUnit
) -> tuple[ConceptNode, ...]:
    """``concepts`` with each ``Unimplemented`` residue's
    :func:`residue_body_keywords` recorded (``ConceptNode.body_keywords``), then
    the unit's :func:`_partly_read_grant` keywords on its first concept;
    ``concepts`` itself when none has any."""
    out: list[ConceptNode] = []
    for c in concepts:
        kws: tuple[str, ...] = ()
        made: tuple[str, ...] = ()
        if c.raw and tag_of(c.node) == "Unimplemented":
            text = c.raw.replace(self_name, "~") if self_name else c.raw
            kws = residue_body_keywords(text)
            made = residue_body_keywords(text, made_only=True) if kws else ()
        out.append(replace(c, body_keywords=kws, made_body_keywords=made) if kws else c)
    extra = _partly_read_grant(unit, tuple(out)) if out else ()
    if extra:
        # On the pump whose grant it is ("creatures you control gain trample and
        # get +1/+1": the grantee is the pump's object — ``crosswalk.
        # pump_keyword_grants``), else the unit's first effect.
        at = next((i for i, c in enumerate(out) if tag_of(c.node) in _PUMP_TAGS), 0)
        out[at] = replace(
            out[at], body_keywords=tuple(sorted({*out[at].body_keywords, *extra}))
        )
    changed = any(a is not b for a, b in zip(out, concepts, strict=True))
    return tuple(out) if changed else concepts


def _perpetual_cards(c: ConceptNode, description: str) -> tuple[str, ...]:
    """What a parked perpetual raise lands on outside the battlefield (the
    ``perpetual_cards`` decoration): each card group's zones
    (``perpetual_rules.EVERYWHERE`` for every card you own), and
    ``perpetual_rules.EARLIER`` for an "it", "that card" or
    "the duplicate" (``clause_grammar.parked_perpetual_change``). A subject on
    the battlefield is the pump rows' (``misparsed_shapes``); a shrink is none."""
    if getattr(c.node, "name", None) not in PERPETUAL_RESIDUES:
        return ()
    change = parked_perpetual_change(
        str(getattr(c.node, "description", None) or ""), description
    )
    if change is None or not change.raises:
        return ()
    out: list[str] = []
    for subject in change.subjects:
        if isinstance(subject, CardGroup):
            out.extend(subject.zones if not subject.owned else (EVERYWHERE,))
        elif isinstance(subject, CardAnaphor) or (
            isinstance(subject, PumpSubject) and subject.recipient == "it"
        ):
            out.append(EARLIER)
    return tuple(dict.fromkeys(out))


#: The digital-only instructions that make a card a later "it perpetually gains
#: prismatic" names (DD2.1, conjure; DD5.1 and DD6.1, a draft from a
#: spellbook).
_CARD_MAKERS = frozenset({"Conjure", "DraftFromSpellbook"})


def mark_perpetual_cards(
    effects: tuple[ConceptNode, ...], unit: AbilityUnit
) -> tuple[ConceptNode, ...]:
    """``effects`` with each parked perpetual raise on cards outside the
    battlefield decorated with what it lands on (``ConceptNode.
    perpetual_cards``, :func:`_perpetual_cards`), and each parked zone move of
    the chain's cards with its zone (``ConceptNode.moves_to``:
    ``clause_grammar.parked_move_zone`` — "conjure X duplicates of it into
    exile", "shuffle those duplicates into your library"). The ``card_boost``
    read (``crosswalk.perpetual.card_boost_zones``) takes these beside phase's
    typed changes; the residue keeps its concept, so no other read moves.
    "Perpetually" is a digital-only mechanic (the repo's digital supplement, DD1.1:
    "A perpetual effect modifies a specific card permanently for the rest of
    the game, regardless of zone changes"). A parked "it perpetually gains
    prismatic" after a typed conjure or draft of the same chain
    (:data:`_CARD_MAKERS`) is marked ``ConceptNode.no_value``
    (``parked_marks.PRISMATIC_RIDER``; the owner's decision 71: a rider on the
    card that instruction made, on his no-value list)."""
    description = str(getattr(unit.node, "description", None) or "")
    out: list[ConceptNode] = []
    changed = False
    made = False  # an earlier instruction of the chain conjured or drafted a card
    for c in effects:
        if tag_of(c.node) == "Unimplemented":
            residue = str(getattr(c.node, "description", None) or "")
            cards = _perpetual_cards(c, description)
            moved = parked_move_zone(residue)
            rider = PRISMATIC_RIDER if made and gains_prismatic(residue) else ""
            if cards or moved or rider:
                c = replace(  # noqa: PLW2901
                    c, perpetual_cards=cards, moves_to=moved or "", no_value=rider
                )
                changed = True
        made = made or tag_of(c.node) in _CARD_MAKERS
        out.append(c)
    return tuple(out) if changed else effects


def mark_populations(
    effects: tuple[ConceptNode, ...], description: str
) -> tuple[ConceptNode, ...]:
    """``effects`` with each mass effect phase types as one object marked
    (``ConceptNode.population``): an effect whose own ability text writes it
    over "each" / "all" of a population and never on a target
    (``clause_grammar.population_effects`` over ``description``, the unit's or
    a modal spell's mode's), the one effect of that tag in the unit, on a
    ``Typed`` filter. Phase types "Regenerate each creature you control" (Wrap
    in Vigor) exactly as "Regenerate target creature you control" (Loxodon
    Hierarch Avatar), with no ``*All`` variant or scope, so only the text tells
    a population from a target. The node is left as phase wrote it; the mark is
    the overlay's (``reads.acts_on_a_group`` reads it)."""
    tags = population_effects(description)
    if not tags:
        return effects
    out: list[ConceptNode] = []
    changed = False
    for c in effects:
        tag = tag_of(c.node)
        if (
            tag in tags
            and tag_of(getattr(c.node, "target", None)) == "Typed"
            and sum(tag_of(o.node) == tag for o in effects) == 1
        ):
            c = replace(c, population=True)  # noqa: PLW2901
            changed = True
        out.append(c)
    return tuple(out) if changed else effects


#: The filter properties a "tokens created with this card" filter carries:
#: ``Token``, with ``Another`` at most ("all other tokens created with this
#: creature" — Faerie Artisans).
_CREATED_WITH_PROPERTIES = frozenset({"Token", "Another"})


def _names_only_tokens(target: object) -> bool:
    """A ``Typed`` filter of tokens and no card type: ``Token``, with
    ``Another`` at most."""
    properties = {tag_of(p) for p in list_field(target, "properties")}
    return (
        tag_of(target) == "Typed"
        and not list_field(target, "type_filters")
        and "Token" in properties
        and properties <= _CREATED_WITH_PROPERTIES
    )


def mark_parked_adds(effects: tuple[ConceptNode, ...]) -> tuple[ConceptNode, ...]:
    """``effects`` with each parked add of mana and each parked creation of
    tokens decorated with the shared clause grammar's reading of it, where
    phase has no typed form for it (``misparsed_shapes`` types the ones it
    has): an ``Unimplemented`` node whose description adds mana
    (``ConceptNode.parked_mana``, ``clause_grammar.parked_mana``: "For each
    artifact or creature card in target opponent's graveyard, add {C}" —
    Spoils of Evil), and a node the ``make_token`` token recovered with its
    count (``ConceptNode.parked_tokens``, ``clause_grammar.parked_token_count``:
    "create a tapped Powerstone token" — Visions of Phyrexia). A clause that
    opens on an event of its own ("Whenever ~ attacks, create a Treasure
    token …" — Luxurious Locomotive) is left unmarked: it happens as that
    event does, which the unit's delivery does not give
    (``deaths._recovered_held`` holds such a clause the same way). The node is
    left as phase wrote it; the mana links read the marks."""
    out: list[ConceptNode] = []
    changed = False
    for c in effects:
        if tag_of(c.node) == "Unimplemented":
            text = str(getattr(c.node, "description", "") or "")
            raw = c.raw or ""
            if opens_on_an_event(text) or opens_on_an_event(raw):
                pass
            elif (read := parked_mana(text)) is not None:
                c = replace(c, parked_mana=read)  # noqa: PLW2901
                changed = True
            elif (
                c.recovered_by == "make_token"
                and (tokens := parked_token_count(raw)) is not None
            ):
                c = replace(c, parked_tokens=tokens)  # noqa: PLW2901
                changed = True
        out.append(c)
    return tuple(out) if changed else effects


def mark_created_with(
    effects: tuple[ConceptNode, ...], description: str
) -> tuple[ConceptNode, ...]:
    """``effects`` with each effect on a filter of tokens alone marked
    (``ConceptNode.created_with_it``) where the ability's own text names the
    tokens created with the card itself
    (``clause_grammar.tokens_created_with_the_card``: "destroy all tokens
    created with this enchantment" — Tombstone Stairwell; "exile all tokens
    created with it" — Arcane Artisan). CR 607.2c: such an ability is linked
    to the card's ability that made them and refers only to the objects that
    ability put onto the battlefield, whoever controls them; phase has no form
    for the link and types every token. The node is left as phase wrote it
    (or as ``misparsed_shapes`` wrote its controller); the mark is the
    overlay's (``reads.names_tokens_it_made`` reads it)."""
    if not tokens_created_with_the_card(description):
        return effects
    marked = tuple(
        replace(c, created_with_it=True)
        if _names_only_tokens(getattr(c.node, "target", None))
        else c
        for c in effects
    )
    return marked if any(c.created_with_it for c in marked) else effects


def mark_sacrificed_its(
    effects: tuple[ConceptNode, ...], description: str
) -> tuple[ConceptNode, ...]:
    """``effects`` with the one sacrifice of an "it" marked by what the
    ability's own text says of it (``ConceptNode.sacrificed_it``,
    ``clause_grammar.sacrificed_it_reading``). Phase types "Target creature's
    controller sacrifices it" (Mercy Killing), "Sacrifice it at the beginning
    of the next end step" (Slave of Bolas) and a "sacrifice this creature" it
    binds to the target (Heart Wolf) as the same node, so only the text tells
    who sacrifices what. The node is left as phase wrote it."""
    its = [
        c
        for c in effects
        if tag_of(c.node) == "Sacrifice"
        and tag_of(getattr(c.node, "target", None)) == "ParentTarget"
    ]
    reading = sacrificed_it_reading(description) if len(its) == 1 else ""
    if not reading:
        return effects
    return tuple(
        replace(c, sacrificed_it=reading) if c is its[0] else c for c in effects
    )


#: The trigger events of a creature's own combat: an ability on one of them
#: carries a combat limit by its event.
_COMBAT_TRIGGER_EVENTS: frozenset[str] = frozenset(
    {
        "attacks",
        "blocks",
        "becomes_blocked",
        "blocksorbecomesblocked",
        "attacksorblocks",
        "attackerunblocked",
        "deals_damage",
    }
)
#: The turn constraints of a trigger, which name whose turn and no condition.
_TURN_CONSTRAINTS: frozenset[str] = frozenset(
    {"OnlyDuringYourTurn", "OnlyDuringOpponentsTurn"}
)


def _carries_a_condition(unit: AbilityUnit) -> bool:
    """Whether any node of the typed ability carries a condition: a
    ``condition`` on any wrapper or the trigger, an activation's
    ``RequiresCondition``, a trigger constraint other than whose turn, an
    "unless" payment, a replacement, a coin flip, a die roll or a vote, a
    comparison on what it takes."""
    for node in unit.iter_typed():
        if isinstance(getattr(node, "condition", None), TypedMirrorNode):
            return True
        if isinstance(getattr(node, "unless_pay", None), TypedMirrorNode):
            return True
        tag = tag_of(node) or ""
        if tag in ("RequiresCondition", "AddTargetReplacement", "Vote") or (
            "Flip" in tag or "Roll" in tag or "Clash" in tag
        ):
            return True
        if tag in ("Cmc", "Power", "Toughness", "Counters") or tag.startswith("Has"):
            return True
    constraint = getattr(unit.node, "constraint", None)
    return (
        isinstance(constraint, TypedMirrorNode)
        and tag_of(constraint) not in _TURN_CONSTRAINTS
    )


def _carries_an_untap_limit(unit: AbilityUnit) -> bool:
    """Whether the typed ability keeps something from untapping (a
    ``CantUntap`` mode or an untap-step effect)."""
    return any(
        "Untap" in (tag_of(node) or "")
        or "CantUntap" in str(getattr(node, "mode", "") or "")
        for node in unit.iter_typed()
    )


def _carries_combat(unit: AbilityUnit) -> bool:
    """Whether the typed ability carries a combat limit: a filter's attacking,
    blocking or combat-relation predicate, or a trigger on its own combat."""
    event = unit.trigger_event or ""
    if event in _COMBAT_TRIGGER_EVENTS or "attack" in event or "block" in event:
        return True
    return any(
        any(word in (tag_of(node) or "") for word in ("Attack", "Block", "Combat"))
        for node in unit.iter_typed()
    )


def _carries_a_quality(unit: AbilityUnit) -> bool:
    """Whether the typed ability carries a chosen quality or a colour: a
    ``Chosen`` predicate, a colour predicate or a colour filter."""
    return any(
        "Chosen" in (tag_of(node) or "")
        or tag_of(node) in ("HasColor", "NotColor", "Color", "ColorIs")
        for node in unit.iter_typed()
    )


#: The mark :func:`mark_unread` writes in place of ``"a condition"`` on a
#: clause phase parks with an "unless" whose escape the controller of the
#: object it acts on takes (``clause_grammar.unless_by_its_controller``):
#: that player's decision (CR 118.12a), which ``links.terms`` records as a
#: decider who may be the controller, not a condition.
UNLESS_BY_ITS_CONTROLLER = "an unless its object's controller decides"

#: The mark of a condition the text states and no node carries
#: (``links.terms.UNREAD_CONDITION`` reads it).
_CONDITION_MARK = "a condition"

#: Each kind of limit :func:`clause_grammar.stated_limits` finds, the test
#: that the typed ability carries it, and the word the mark writes.
_UNREAD_LIMITS: dict[str, tuple[Callable[[AbilityUnit], bool], str]] = {
    "untap": (_carries_an_untap_limit, "a limit"),
    "condition": (_carries_a_condition, _CONDITION_MARK),
    "combat relation": (_carries_combat, "a combat relation"),
    "combat state": (_carries_combat, "a combat state"),
    "chosen quality": (_carries_a_quality, "a chosen quality"),
}

#: The effects of each instruction family a stated limit's sentence names
#: (``clause_grammar._LIMITED_VERBS``), by phase's tag or, for a clause phase
#: left unparsed, the recovery's concept.
_VERB_FAMILIES: dict[str, frozenset[str]] = {
    "damage": frozenset(
        {
            "DealDamage",
            "DamageAll",
            "DamageEachPlayer",
            "EachSourceDealsDamage",
            "deal_damage",
        }
    ),
    "destroy": frozenset({"Destroy", "DestroyAll", "destroy"}),
    "exile": frozenset({"ChangeZone", "ChangeZoneAll", "exile"}),
    "return": frozenset(
        {"Bounce", "BounceAll", "ChangeZone", "ChangeZoneAll", "bounce"}
    ),
    "sacrifice": frozenset(
        {"Sacrifice", "SacrificeAll", "ChooseAndSacrificeRest", "sacrifice"}
    ),
    "shrink": frozenset({"Pump", "PumpAll", "PutCounter", "PutCounterAll"}),
    "fight": frozenset({"Fight"}),
    "library": frozenset({"PutAtLibraryPosition", "ChangeZone", "ChangeZoneAll"}),
    # the mana family's instructions (``links.mana``); a creation phase left
    # unparsed is the recovery's ``make_token`` ("At the beginning of your end
    # step, if you didn't play a card from exile this turn, create a tapped
    # Powerstone token" — Visions of Phyrexia: the link a condition)
    "add": frozenset({"Mana"}),
    "create": frozenset({"Token", "make_token"}),
}


def mark_unread(
    effects: tuple[ConceptNode, ...], description: str, unit: AbilityUnit
) -> tuple[ConceptNode, ...]:
    """``effects`` marked with each limit the ability's own text states that no
    node of its typed ability carries (``ConceptNode.unread``): the text's
    words (``clause_grammar.stated_limits``) against the structure
    (:data:`_UNREAD_LIMITS`), on each effect of an instruction family the
    sentence stating the limit names (:data:`_VERB_FAMILIES`). Phase types
    "{3}, {T}: Choose a card name, then reveal a card at random from your
    hand. If that card has the chosen name, ~ deals 2 damage to any target"
    (Cursed Scroll) with no condition, and "{T}: ~ deals 1 damage to target
    creature it's blocking" (Goblin Snowman) as damage to any creature. The
    node is left as phase wrote it; the links read the mark (an ability that
    carries one counts once)."""
    if not effects:
        return effects
    effects = _mark_untyped_shapes(effects, description, unit)
    sentences = sentence_limits(description)
    if not any(limits for _verbs, limits in sentences):
        return effects
    out: list[ConceptNode] = []
    changed = False
    at = 0
    for c in effects:
        key = c.concept if tag_of(c.node) == "Unimplemented" else tag_of(c.node)
        families = {verb for verb, tags in _VERB_FAMILIES.items() if key in tags}
        # the first sentence from the last one used that holds its verb
        found = next(
            (i for i in range(at, len(sentences)) if families & sentences[i][0]),
            None,
        )
        if found is None:
            out.append(c)
            continue
        at = found
        unparsed = tag_of(c.node) == "Unimplemented"
        words = tuple(
            word
            for kind, (carries, word) in _UNREAD_LIMITS.items()
            if families & sentences[found][1].get(kind, frozenset())
            and (
                not carries(unit)
                # a clause phase left unparsed carries no combat limit of its
                # own, whatever its trigger ("it deals 2 damage to each
                # creature blocking it" — Trailblazer's Torch)
                or (unparsed and kind in ("combat relation", "combat state"))
            )
        )
        if c.recovered_by == "make_token":
            # a creation phase left unparsed takes its stated condition and no
            # other mark: the mana family's token link is the only link built
            # at it, and a limit mark would reach the whole ability's other
            # links (``deaths``' "the text states a limit")
            words = tuple(w for w in words if w == _CONDITION_MARK)
        if "a condition" in words and _unless_by_its_controller(c):
            # "destroy target permanent unless its controller has ~ deal
            # damage to them equal to his power" (Combustion Man): the
            # condition is that player's decision
            words = tuple(
                UNLESS_BY_ITS_CONTROLLER if w == "a condition" else w for w in words
            )
        if words:
            c = replace(c, unread=(*c.unread, *words))  # noqa: PLW2901
            changed = True
        out.append(c)
    return tuple(out) if changed else effects


def _unless_by_its_controller(c: ConceptNode) -> bool:
    """Whether ``c`` is a clause phase parked with an "unless" it could not
    attach (``reads.PARKED_UNLESS``) on an object other than the card and not
    named yours, whose escape that object's controller takes
    (``clause_grammar.unless_by_its_controller``)."""
    return (
        tag_of(c.node) == "Unimplemented"
        and getattr(c.node, "name", None) == PARKED_UNLESS
        and TARGET_OBJECT in c.subject
        and not {SELF, YOURS} & set(c.subject)
        and unless_by_its_controller(str(getattr(c.node, "description", None) or ""))
    )


#: The targeted instructions that take a permanent off the battlefield.
_TARGETED_REMOVALS: frozenset[str] = frozenset(
    {"Bounce", "Destroy", "ChangeZone", "PutAtLibraryPosition"}
)


def filter_controller_tag(filt: object) -> str | None:
    """A filter's ``controller`` field as a tag."""
    value = getattr(filt, "controller", None)
    return value if isinstance(value, str) else tag_of(value)


def _mark_untyped_shapes(
    effects: tuple[ConceptNode, ...], description: str, unit: AbilityUnit
) -> tuple[ConceptNode, ...]:
    """Four shapes in which the typed node itself says more than the text:

    * a clause phase left unparsed that limits when, how often or with what
      the ability is used (``clause_grammar.parked_limit``): ``"a limit"``;

    * a mass instruction over a bare filter after a clause phase left
      unparsed ("Separate all creatures target player controls into two
      piles. Destroy all creatures in the pile of that player's choice" — Do
      or Die: an ``Unimplemented`` head, then ``DestroyAll`` of every
      creature): the head chose what it takes, ``"a narrowing"``, and of one
      player's where the head names one (``clause_grammar.names_one_players``);
    * an exile of an earlier target with no origin, in an ability whose text
      sets up "would die … exile it instead" and holds no typed replacement
      (Runesword: phase types the replacement as an exile of the targeted
      creature): ``"a replacement"``, an instruction that takes nothing
      itself (CR 614.1a);
    * an instruction after a clause phase left unparsed as "Otherwise" (its
      ``name``): the text's alternative to the condition before it, typed as
      a plain next step: ``"a condition"``."""
    unparsed: ConceptNode | None = None
    chooser = next(
        (
            c
            for c in effects
            if tag_of(c.node) == "TargetOnly"
            and filter_controller_tag(getattr(c.node, "target", None)) == "ScopedPlayer"
        ),
        None,
    )
    replacement = states_exile_instead(description) and not any(
        tag_of(n) == "AddTargetReplacement" for n in unit.iter_typed()
    )
    out: list[ConceptNode] = []
    changed = False
    otherwise = False
    for c in effects:
        tag = tag_of(c.node) or ""
        target = getattr(c.node, "target", None)
        words: tuple[str, ...] = ()
        # the instruction after a parked "Otherwise" happens only when the
        # sentence before it does not ("If no counters were removed this way,
        # put a flood counter … Otherwise, add {C}{G}{U}" — Bounty of the
        # Luxa: phase types it as a plain next step)
        after_otherwise = otherwise and tag != "Unimplemented"
        if tag == "Unimplemented" and not c.recovered_by:
            unparsed = c
            otherwise = otherwise or getattr(c.node, "name", None) == "otherwise"
            if parked_limit(str(getattr(c.node, "description", None) or "")):
                # "Activate no more times each turn than the number of snow
                # Swamps you control" (Withering Wisps)
                words = ("a limit",)
        elif (
            unparsed is not None
            and tag.endswith("All")
            and tag_of(target) == "Typed"
            and getattr(target, "controller", None) is None
            and not list_field(target, "properties")
        ):
            head = str(getattr(unparsed.node, "description", None) or "")
            if names_the_population(head, list_field(target, "type_filters")):
                words = ("a narrowing",)
                if names_one_players(head):
                    words = (*words, "one player")
        if (
            tag_of(target) == "Typed"
            and getattr(target, "controller", None) is None
            and tag in _TARGETED_REMOVALS
            and names_your_own_target(description)
            and not list_field(target, "properties")
        ):
            # "Return target permanent you both own and control to your hand"
            # (Obelisk of Undoing), typed with no controller: yours
            words = (*words, "yours")
        if (
            tag.endswith("All")
            and chooser is not None
            and "Another" in [tag_of(p) for p in list_field(target, "properties")]
            and (kept := each_player_keeps(description)) is not None
        ):
            # "Each player chooses three nonland permanents they control.
            # Destroy all other nonland permanents" (Fall of the First
            # Civilization): each player keeps that many
            words = (*words, f"keeps {kept}")
        if (
            tag == "Unimplemented"
            and not c.recovered_by
            and out
            and tag_of(out[-1].node) == "Sacrifice"
            and another_creature(str(getattr(c.node, "description", None) or ""))
        ):
            # "sacrifices an artifact creature and a nonartifact creature of
            # their choice" (Perilous Predicament): the parked second object
            out[-1] = replace(out[-1], unread=(*out[-1].unread, "also a creature"))
            changed = True
        if (
            replacement
            and tag == "ChangeZone"
            and getattr(c.node, "destination", None) == "Exile"
            and getattr(c.node, "origin", None) is None
            and tag_of(target) == "ParentTarget"
        ):
            words = ("a replacement",)
        if after_otherwise:
            words = (*words, "a condition")
        if words:
            c = replace(c, unread=(*c.unread, *words))  # noqa: PLW2901
            changed = True
        out.append(c)
    return tuple(out) if changed else effects


def _unit_descriptions(tree: ConceptTree) -> dict[int, str]:
    """id(unit) → its own text: the unit's ``description``, or — for a modal
    spell whose modes phase writes as description-less abilities — the card's
    mode description in the same position."""
    out: dict[int, str] = {}
    modes = tree.card_modal_mode_descriptions
    abilities = [u for u in tree.units if u.origin == "ability"]
    by_mode = bool(modes) and len(modes) == len(abilities)
    for unit in tree.units:
        text = getattr(unit.node, "description", None)
        if not text and by_mode and unit in abilities:
            text = modes[abilities.index(unit)]
        out[id(unit)] = saga_chapter_text(str(text or ""), tree.oracle or "")
    return out


def _unparsed_cost(leaf: object) -> tuple[str, str] | None:
    """What a cost phase could not parse gives up, where the shared clause
    grammar reads its clause, as ``(what, tag)``: ``terms.What`` and the tag
    of the cost leaf phase types for it elsewhere. A counter removed from a
    permanent of yours that is not the card itself ("Remove a +1/+1 counter or
    a charge counter from a permanent you control" — Ion Storm:
    :func:`~mtg_utils._card_ir.clause_grammar.parse_clause`'s
    ``remove_counter``, :func:`read_clause`'s ``Permanent`` and :data:`YOURS`
    marks, no :data:`SELF`) is a typed ``RemoveCounter``'s
    ``other_counters``. ``None`` for any other leaf."""
    if tag_of(leaf) != "Unimplemented":
        return None
    text = getattr(leaf, "description", None)
    if not isinstance(text, str) or parse_clause(text) != "remove_counter":
        return None
    _scope, subject, _zones = read_clause(text)
    # "Permanent": the clause's type word (:data:`_TYPE_WORDS`)
    if "Permanent" in subject and YOURS in subject and SELF not in subject:
        return "other_counters", "RemoveCounter"
    return None


def mark_unparsed_costs(tree: ConceptTree) -> None:
    """Leave on each node of ``tree`` phase could not parse (every typed node
    under its units, and every leaf of their costs) the reading of the cost
    it is (:func:`_unparsed_cost`), as :data:`~mtg_utils._card_ir.crosswalk.
    core.UNPARSED_COST_ATTR`, so the links read the tree
    (``crosswalk.core.unparsed_cost_reading``), never the clause's text. An
    attribute beside the node's fields: the mirror is not written."""
    for unit in tree.units:
        leaves = (leaf for c in unit.costs for leaf in iter_cost_leaves(c.node))
        for node in (*unit.iter_typed(), *leaves):
            read = _unparsed_cost(node)
            if read is not None:
                object.__setattr__(node, UNPARSED_COST_ATTR, read)
            copies = (
                namesakes_in_your_graveyard(
                    str(getattr(node, "description", "")), tree.name
                )
                if tag_of(node) == "Unimplemented"
                else 0
            )
            if copies:
                object.__setattr__(node, NAMESAKES_ATTR, copies)


def apply_unimplemented_recovery(
    tree: ConceptTree, allowlist: dict[str, TokenRule] | None = None
) -> ConceptTree:
    """Re-decorate every recoverable ``other``/``Unimplemented`` node in
    ``tree`` via the shared clause grammar, admitting only ``allowlist``
    tokens (:data:`ALLOWLIST` by default).

    Scans ``unit.effects`` (role=effect) ONLY, splitting a compound clause
    into its instructions (:func:`recover_concepts`); a granted ability's body
    is recovered where the shared walk reads it
    (``crosswalk.iter_nested_granted_effect_concepts``). A genuine cost/static
    ConceptNode (``unit.costs`` / ``unit.statics``) is never re-decorated;
    that migrates later, per-key. A STATIC-shaped clause CAN still be
    recovered today when phase parks it in a role=effect Unimplemented node
    (its own static parser having failed — Staff of the Ages), via
    :func:`~mtg_utils._card_ir.clause_grammar.static_token`. Returns the
    SAME ``tree`` object (identity) when nothing changed (the empty-allowlist
    fast path this commit ships behavior-neutral).
    """
    table = ALLOWLIST if allowlist is None else allowlist
    if not table:
        return tree

    mark_unparsed_costs(tree)
    mark_parked_lines(tree)
    before = l1_identity(tree)
    changed = False
    new_units = []
    descriptions = _unit_descriptions(tree)
    for unit in tree.units:
        # A granted body's residues: recovered here, served by the shared
        # granted walk (``crosswalk.iter_nested_granted_effect_concepts``).
        for _kind, body in iter_nested_granted_bodies(unit.node):
            granted = tuple(walk_effect_chain(body))
            recovered = mark_parked_adds(
                recover_concepts(granted, None, table, tree.name, described_by=unit)
            )
            if recovered is not granted:
                object.__setattr__(body, GRANTED_RECOVERY_ATTR, recovered)
        new_effects = mark_parked_adds(
            mark_unread(
                mark_created_with(
                    mark_sacrificed_its(
                        mark_populations(
                            mark_perpetual_cards(
                                _with_body_keywords(
                                    recover_concepts(
                                        unit.effects, unit, table, tree.name
                                    ),
                                    tree.name,
                                    unit,
                                ),
                                unit,
                            ),
                            descriptions[id(unit)],
                        ),
                        descriptions[id(unit)],
                    ),
                    descriptions[id(unit)],
                ),
                descriptions[id(unit)],
                unit,
            )
        )
        if new_effects is not unit.effects:
            changed = True
            new_units.append(replace(unit, effects=new_effects))
        else:
            new_units.append(unit)

    if not changed:
        return tree

    out = replace(tree, units=tuple(new_units))
    assert_substrate_pure(before, out)
    return out


__all__ = [
    "ALLOWLIST",
    "ANY_TARGET",
    "CARD",
    "CLAUSE_MARKS",
    "EACH_OBJECT",
    "EACH_PERMANENT",
    "FOR_EACH",
    "IMPERATIVE",
    "MANY",
    "MASS",
    "ON_SELF",
    "OTHER_CHOOSER",
    "OTHER_PLAYER",
    "PARKED_PREVENTION",
    "PLAYER",
    "POWER_SCALED",
    "SAME_NAME_AS_TARGET",
    "SELF",
    "TARGETED",
    "TARGET_OBJECT",
    "THEIRS",
    "TO_SELF",
    "YOURS",
    "YOUR_TARGET",
    "TokenRule",
    "apply_unimplemented_recovery",
    "done_by_another",
    "is_theirs",
    "is_yours",
    "mark_unread",
    "read_clause",
    "recover_concepts",
    "recovered_on",
]
