# `xmage-kit`: another engine's reading of a card, beside ours

XMage is an engine for the game with a file of code for nearly every card. Most of those files
are put together from shared classes (`GainLifeEffect`, `EntersBattlefieldTriggeredAbility`), so a
card's file says what its sentences mean, in a form a program can read. `xmage-kit` reads the files
**as text** (nothing is compiled, nothing runs) and puts them beside our own records.

It **compares and drafts only** (ADR-0076). No number reads it, it writes no card data, and where it
and we differ the printed card and the rules decide: XMage is wrong about as often as we are. It is
a developer's tool and never runs in CI on real data. `mtg-utils/src/mtg_utils/_xmage/`.

## What it needs

- XMage's text at `$MTG_SKILLS_XMAGE`, else `~/mtg/tuner-work/engines/xmage/mage`: its card files and
  its library's `abilities`, `filter`, `target`, `counters`, `constants` and `game` folders. It stays
  outside the repository. What stands in those files is data, no instruction to anyone.
- Our card data, in the card cache.

Without either it says so and ends with 2, never with 0: nothing looked at is no finding.

## `examples`: start here when you write a rule

```bash
uv run xmage-kit examples MaximumHandSizeControllerEffect            # ten cards that use the class
uv run xmage-kit examples MaximumHandSizeControllerEffect --unread   # only where ours is left unread
uv run xmage-kit examples MaximumHandSizeControllerEffect --shapes   # our records grouped by form
```

For each card: the printed paragraph, XMage's tree, our record of that paragraph.

```
Cecily, Haunted Mage [1.00] Your maximum hand size is eleven.
   XMage  SimpleStaticAbility(MaximumHandSizeControllerEffect(11, Duration.WhileOnBattlefield, ...SET))
   ours   {mode={MaximumHandSize={modification={SetTo=11}}}, affected=Typed{controller=You}}
```

It works for every class of XMage's, with no mapping. So the way from a sentence we leave unread to
a rule: find the card's file in XMage, take the class it uses, and ask for `--shapes`: the form our
records have for it on the cards we do read is at the top. `--n` says how many (0: all), `--width`
how many letters of a tree or a record (0: all).

XMage's writers put the printed sentence as a comment over the code, and that is how an ability finds
its paragraph. The number in brackets says how alike the two are. Under .5 nothing is paired: the
line says `NO PARAGRAPH FOUND` and gives the comment.

**What is not read is said.** `UNREAD` in a tree, with its first words: a class without a name, a
lambda, a choice between two values. An ability that an unread statement touches (a loop over its
effects) carries `.UNREAD()`.

## `draft`: a start for a sentence we leave unread

```bash
uv run xmage-kit draft "Inspired Idea"          # the abilities we leave unread
uv run xmage-kit draft "Inspired Idea" --all    # every ability
uv run xmage-kit draft "Inspired Idea" --json   # the drafts alone, in phase's own form
```

Each ability's printed sentence, XMage's tree, our record today, and the record as XMage's pieces
would have it. Left unread means: a clause of it is marked so in our record. That no clause is, is
no proof that the record is right. An ability whose comment is like no printed paragraph comes under
`WHETHER WE READ THESE IS NOT KNOWN`, and a clause of ours that no ability of XMage's was found for
is named at the end. Where a piece is not mapped the draft has a `HOLE`, and under it what helps to fill
it: the piece's constructors, its file, how many cards use it, and the three forms our own records
have most often on those cards.

```
DRAFT, checked by nobody: Inspired Idea, from Mage.Sets/src/mage/cards/i/InspiredIdea.java
...
  HOLE MaximumHandSizeControllerEffect(3, Duration.EndOfGame, ...REDUCE)
    why: MaximumHandSizeControllerEffect
    MaximumHandSizeControllerEffect(int handSize, Duration duration, HandSizeModification ...)
    55 cards use it; our most frequent forms:
      23 {mode=NoMaximumHandSize, affected=Typed{controller=You}}
```

Nobody has checked a draft. Read the card and its rules, then write a rule for the sentence's
pattern; the draft is where the form comes from, never the answer. A piece of no card that both
read is named `UNPROVEN`. Whoever ports any of XMage's own code into the repository puts its
licence's notice (printed under the draft) with it.

## `compare`: what we and XMage read differently

```bash
uv run xmage-kit compare ..                  # one tree, here this checkout: every difference
uv run xmage-kit compare <base> <head>       # two trees or commits: only what is new in the second
uv run xmage-kit compare .. --piece GainLifeEffect      # only abilities with this piece
```

An ability made of mapped pieces alone is translated into our records' form and set beside ours.
With two trees it tells only what is NEW: an ability that was the same and now differs or is left
unread, and one that was unread and is now read otherwise than XMage reads it. It always says how
many were compared, how many were not, the twenty pieces most often missing, and each card that a
fault of our own kept out (`REFUSED`), which is to be mended.

Exit 0: none. 3: some. 2: it could not look, or nothing was compared; with `--piece` it then says
which pieces are missing beside that one, the most frequent first.

On 2027-01-02, with 162 of XMage's classes mapped (27 of them filters): 9,051 abilities compared, 8,854
the same, 11 the same but for "creature", 168 different, 18 we leave unread; 51,207 not compared, for a
piece that is not mapped, and none refused for a fault of our own. Of the 168, 68 are ours, 57 XMage's
mistakes, 1 a piece's (Silver Shroud Costume, whose Equipment our record names by phase's `ParentTarget`),
and 42 neither's: Awaken, which our record has beside the spell's own effect and XMage as an
ability apart; one sentence of the card that XMage builds as several abilities ("gets +4/+4 and has
vigilance and lifelink", Batterskull; eminence, once for each zone, The Ur-Dragon); "+2/+1, and each other creature
+1/+1", which XMage builds as +1/+0 on top of +1/+1 for all (Phalanx Tactics); "mana value 4 or 5" as two
numbers or as a span (Transit Mage); two targets said one by one or as "two" (Stand Together); and a few
where phase writes otherwise than XMage's arguments can tell (Edgewalker, Zenith Festival). So a
difference is a question for the printed card, no verdict.

**How two records are compared** (`compare.normal` and `settled`; each step names its cards in the
code). Resting values (null, false, empty) are dropped. The lists of a filter, a token's types,
colours and keywords, and the parts of a cost are sets, for costs are paid in any order (CR 601.2h).
"You may" on an event and again on its first instruction is one "may". A kind that only one card
type has says that type too ("Vehicle" is "artifact Vehicle"). In a STATIC boost a subtype with or
without "Creature" is one, and "as long as it's a creature" likewise (Depala, Pilot Exemplar and
Earth Surge print it; a permanent that is no creature has no power, CR 208.3). A boost made on
resolution is another matter, for it chooses its permanents then: one that is the same but for
"creature" is counted on a line of its own. A subtype's hyphen is a space, and a name is the same in
small letters. "Card" beside a name or a property says nothing, nor does "permanent" beside a
permanent's card type; beside a subtype alone "permanent card" says more, and is kept.

Phase writes some things in two ways, and these are one here: "you and target opponent each draw" as
one instruction for both or one for each; a player who was chosen and is named again; "its power" and
"this creature's power" where the ability is about the permanent alone; "for each card in your hand"
and "the number of cards in your hand"; "if you do" behind a "you may", and that it stands behind it;
and whom the body targets, which a trigger sometimes names beside an event that has no player. So is
"whenever one or more other creatures die", once each turn, and "whenever a creature dies": it happens
as the first of them dies.

And these, each with its cards in `compare._said_alike`: "one of these kinds" inside a filter, and one whole
filter for each; "up to one target" and an optional target; "it gains" as the permanent or as the target before;
"you lose life" with its player and without; one card left to put somewhere has no order; how long a permission to
play an exiled card lasts, said once; "can't be blocked by Walls" and "by Wall creatures", for only a creature
blocks (CR 509.1a); no kind on what is enchanted or equipped, for XMage's effect says none; "there is
one", "there are one or more" and "not none"; "not three or more" and "two or fewer"; that what is
sacrificed is yours (CR 701.21a); and all the modes for the entwine cost (CR 702.42a), on the choice and
on the keyword.

"X. If ..., Y **instead**" and "if ..., Y. Otherwise, X" are one class of XMage's, which does not tell
them apart (`compare._either_way`). A rule for "this creature and land creatures you control" is one
definition of ours and two of XMage's, and so is "can't attack or block" (`compare._each_rule`).

**Not compared**, each for its reason (`compare.NOT_COMPARED`, `compare.RESTING`):

| field | why |
|---|---|
| `description` | the printed words |
| `target_prompt` | the words phase asks with |
| `printed_clause` | where in the card's words phase read it |
| `mode_descriptions` | the printed words of each mode |
| `uses_tracked_set` | how phase hands the things an instruction made to a later one |
| `instruction_join` | whether the card says "then" or begins a sentence |
| `declares_chosen_group` | how phase joins a target to the next sentence |
| `entry_onset`, only where it is `WithEntry` | phase's resting value |
| `damage_kind`, only where it is `Any` | phase's resting value on every trigger |
| `target_choice_timing`, only where it is `Stack` | the usual time; any other is compared |
| `sub_link`, but for the instruction behind a "may" or a condition | how phase joins two sentences; behind one that may not happen it says whether the next one happens all the same, and is compared |
| `kind`, on an ability's own record | follows from the list it stands in |

What stands on the card's record and on no ability is not looked at either: additional costs, a
cheaper way to cast, how many copies a deck may hold. And **where our record says MORE than XMage's
file, nobody is told**: the abilities are XMage's, and each looks for its like among ours.

**The pairing.** The face by its name, then the kind (spell, trigger, activated, static), then the
nearest by the printed text. Where XMage's comment holds the whole card (Nissa Revane), a real
difference may be shown beside another ability of the card: look at the card, not only at the pair. No
ability of that kind in ours is a difference. Where another ability
of the face has a piece that is not mapped, the difference comes apart under its own heading, with
that piece's name: it may be the other ability's.

**At a merge.** `slice-kit pre-review` runs `compare <base> <head>` where a slice touches
`_card_ir/` or the phase pin, and shows it as section 15 for the reviewer. It never sends a slice
back: XMage is wrong too often for that.

## The pieces

`_xmage/pieces/` holds one small function for each of XMage's classes. It takes the node of one
construction (`x.name`, `x.args`, `x.calls`) and gives one KIND of thing:

| kind | what it is | file |
|---|---|---|
| `Amount` | a number that is counted | `values.py` |
| `Filter`, `Predicate` | which objects; what narrows them | `targets.py` |
| `Target`, `Pointer` | what may be chosen, and how many; which of the targets an effect means | `targets.py` |
| `Cost`, `Condition` | what is paid; what has to be so | `costs.py` |
| `Effect` | one instruction | `effects.py` |
| `Static` | what holds while the permanent is there | `effects.py` |
| `Head` | the ability itself: its event, its cost, and the effects and targets in it | `heads.py` |

A new file there needs the word test's leave (`DRAFTS_NODES` in
`test_no_words_said_otherwise.py`), for these five build phase's typed records. Put a piece in one
of them.

**Reading the arguments.** `only(args, kind, kind, ...)` reads each argument in its order, gives
None for one that is not there, and refuses one left over; texts are dropped first, for they are
words. `need(x, value)` refuses where the piece says nothing without that argument. The readers:

| reader | reads | gives |
|---|---|---|
| `fixed` | a number in the file | `{"type": "Fixed", "value": 2}` |
| `amount` | that, or a counted one | that, or the count's own form |
| `size` | a power or a toughness in an INSTRUCTION | the same, a counted one inside a `Quantity` |
| `duration`, `flag` | `Duration.EndOfTurn`; `true` | `"UntilEndOfTurn"`; `True` |
| `filtered` | any filter with all that is added to it | the filter's form |
| `predicate` | what one `add(...)` asks for: a kind, a supertype, whose it is, or a piece | a `Predicate` |
| `counted(form)` | nothing: it wraps what phase counts | an `Amount` |
| `constant(value, "SubType")` | a constant of one of XMage's lists | its name, or None |
| `use(value, Cost)` | whatever has a piece of that kind | the piece's answer |

Nothing is guessed. An unknown class, an argument nobody names, a call that is on no list, an
unknown constant or mana symbol, a target no effect takes, and anything the reader could not read
raise `Unmapped` with the name. `compare` skips that ability and counts it under the name; `draft`
writes the hole. A piece that breaks on a card names the card under `REFUSED`, and the rest goes on.

XMage's own defaults are read from its constructors and written into the piece: the
`BoostTargetEffect` made without a duration lasts until end of turn, because its constructor says
so. A default of OURS stands in for nothing.

**What an `Effect` says of itself.** `aims=True`: it acts on the ability's target, and the walk puts
that target into its `target`. An effect on the permanent itself, on its controller or on all of
something does not aim: it writes its own `target`. `link`: what stands beside the instruction (its
`duration`, `optional`, `condition`). And for a WRAPPER, an effect that holds others:

| field | what it is | where it comes out |
|---|---|---|
| `inner` | the effects XMage puts inside this one, as nodes | each an instruction behind it |
| `on_inner` | what the FIRST of them says beside its own: "if you do", a condition | on that one instruction alone |
| `otherwise` | what happens where that is not so | `else_ability` on the same instruction |
| `within` | the field of `effect` that holds them instead: a delayed trigger, a granted ability | the whole chain in that field |
| `holds` | whole abilities it makes: an emblem's | each in the list of `effect` for its kind |

"If ..., X **instead**" is no `otherwise`: our records have the usual instruction first and the other
behind it, with a condition whose name ends in `Instead`. Put both into `inner`, the second as an
`Effect` of its own: `inner=[usual, Effect(None, inner=[other], on_inner={"condition": ...})]`.

`InfoEffect` stays a hole on purpose. It does nothing: it is a sentence of the card that XMage carries out
elsewhere, in the card's own class or nowhere, so what it says is known to its text alone.

A wrapper's target pointer goes to every effect inside it, over one of their own, because XMage
hands it on so. A pointer on an effect that acts on no target is a hole with its name.

**One class, several instructions.** "Search your library for a card, put it into your hand, then
shuffle" is one class of XMage's and three instructions of ours. Such a piece has no `effect` of its
own and gives them as `inner`, each an `Effect` (`effects._search`).

**What a `Head` says of itself.** `handed`: whom the event hands to the effects as their target ("deals
combat damage to a player: THAT player ..."), a `Target` like one that is chosen. `also`: the other
abilities of ours that one class of XMage's stands for (Madness is a keyword, a trigger and a
replacement; a Saga, one trigger for each chapter); `alike=True` where what is added to the ability goes
to each of them ("when this enters and whenever ..."). A keyword with a cost is an ability of the kind
`keywords`: a `Head` with the keyword's entry in its `fields` and nothing in it. Beam me up's entry is
that of a keyword whose cost is not mana alone, and leaves out that the card is cast so only as an instant
or sorcery and is exiled on leaving the stack if that cost was paid (CR 702.196a): Flashback's kind, never
Escape's, which may come again.

**A choice among several.** XMage puts a mode on the ability (`addMode(new Mode(effect))`), with its own
targets and effects, and what the ability itself does is the first. The walk writes all of them into
`mode_abilities`, beside `modal` with how many may be chosen (`setMinModes`, `setMaxModes`; without them
one). A mode with a cost of its own or worth a number of points is refused by that call's name.

**What follows from the target.** XMage has one class where our record says more beside the target:
the zone a card comes from, that a card out of any graveyard comes under YOUR control, that a counter
on a player is an instruction of another name. `effects.by_target` adds these behind the walk, for
every piece. So a piece that moves its target names only where it goes. A target says too how a later
instruction names it: `Target.again`, which for a player is another form than "the target before".

**Two effects, one instruction.** "Gets +2/+2 and gains flying" is two effects of XMage's and one
instruction of ours. The walk joins neighbours that change the same things for the same time
(`effects.joined`). A piece that changes something otherwise than by a size gives it as
`effects.changed(who, modifications, duration)`, with None for the ability's target, and it joins by
itself: that is all a new `GainAbility...` piece has to do. XMage's boost is for creatures by its class and its
keyword for what the filter says, so two that differ in "creature" alone are joined for creatures
(`effects.one_who`), in a static ability too.

**A number divided among targets** ("4 damage divided as you choose") stands on XMage's TARGET: the target piece
gives it as `Target.dealt`, and the walk writes it into the damage, with `distribute`. A counted one is read only
where it is the player's X.

**The form by the place.** Phase says some things otherwise in another place. A piece is not told
where it stands: it gives the form an INSTRUCTION has, and one step behind the walk
(`heads.placed`) turns it by the list its record stands in.

| | in an instruction | as a trigger's own condition | in a static ability | on an activation |
|---|---|---|---|---|
| "it's your turn" | `IsYourTurn` | `DuringPlayersTurn` with its player | `DuringYourTurn` | `DuringYourTurn` |
| "you control three or more" | `QuantityCheck` | `QuantityComparison` | `QuantityComparison` | `QuantityComparison` in a `RequiresCondition` |
| "you control one" | the same, one or more | `ControlsType` | `IsPresent` | the same, one or more |
| the X of a cost | `Variable X`; as the size of a boost a `Variable` of its own | `CostXPaid` where the permanent was cast for it, else `Variable X` | `CostXPaid`, inside an instruction too | |

For a condition: write its piece with the instruction's form, and where a trigger or a static ability
says it otherwise, its row in `costs.ELSEWHERE`, by the form's `type`. One that is not there is said
alike everywhere. "Not", "and" and "or" pass the place on to what they hold. Which form stands where:
`examples <condition> --shapes`. A condition on an ACTIVATION ("activate only if ...") goes through
`costs.restriction`, into `activation_restrictions`. A condition on the EVENT (`withTriggerCondition`:
"whenever you draw a card during an opponent's turn") is asked as it happens and never again:
`costs.as_it_happens` gives it as `constraint` or as an `EventTime`.

**What the walk does not take up**: `setTargetAdjuster`, and a second condition beside the first. Both
are holes with their names.

**One class, two kinds.** XMage has one class where phase has two forms. A boost for as long as the
permanent is there (`Duration.WhileOnBattlefield`) is a `Static`; with any other duration it is an
`Effect`. The two hold their sizes otherwise:

| | fixed | counted |
|---|---|---|
| in a `Static` | `{"type": "AddPower", "value": 1}` | `{"type": "AddDynamicPower", "value": <the count>}` |
| in an `Effect` | `"power": {"type": "Fixed", "value": 1}` | `"power": {"type": "Quantity", "value": <the count>}` |

`effects._boost(x, sizes, lasts, who)` is that difference, once: give it who gets the boost, and a
new piece for a boost of the permanent itself, of the enchanted or of the equipped creature is the
reading of its arguments and this one call. `each=True` where several get it, `who=None` for the
ability's target.

## To add a piece

With `BoostSourceEffect`, "this creature gets +1/+0 until end of turn", as the example. All from
`mtg-utils/`.

1. **Its constructors and ten cards.** `uv run xmage-kit examples BoostSourceEffect` for the cards;
   `draft "Shivan Dragon" --all` prints the constructors under the hole. Which argument may be
   missing, and what XMage then takes, is in the class's file, whose place is printed there too.
2. **The form of ours.** `uv run xmage-kit examples BoostSourceEffect --shapes`: the forms at the top
   are what the piece has to give. Here: an instruction with its `target` the permanent itself, and a
   static ability with the same under `affected`.
3. **Write the function** in the file of its kind, under `@piece("BoostSourceEffect")`. A call on it
   that means something, and that the function reads itself, is named in `reads=`; every other call
   but the wording ones is refused.
4. **Ask every card.** `uv run xmage-kit compare .. --piece BoostSourceEffect`: how many abilities
   with it are the same, how many differ, and what the others lack. It ends with 3 where some differ.
   `--piece` counts the piece it names as proved even where it is `unproven`.
5. **Read every difference against the printed card**, its rules by `rules-lookup`, and sort it. The
   piece is wrong: mend it. The same said otherwise: one line in the normal form, naming the cards.
   Ours is wrong: a finding for the parser, never mended here. XMage is wrong: leave it.
6. **Its row in `tests/mtg-utils/test_xmage_pieces.py`.** `ROWS["BoostSourceEffect"]` is a card of
   the committed snapshot (`tests/fixtures/card_snapshot.json`) that step 4 finds the same (its last
   line names them), and the ability as you write it yourself, in XMage's order of arguments:

   ```python
   "BoostSourceEffect": ("<card>", made("SimpleActivatedAbility(new ...)", "addCost(...)")),
   ```

   `made` is a permanent's ability with the calls on it, `spell(effect, aim=target)` a spell's. Names
   XMage's library must know (a token, a filter with a name) stand in `_xmage_folder.py`. Each other
   arm of the piece (here the static one, and a counted size) gets a row in the tests below, and each
   thing it refuses a row in `REFUSED`. No card of the snapshot has it: `uv run build-card-snapshot
   --no-scan --names "<card>"` adds one (`docs/dev/testing.md`).
7. `uv run pytest ../tests/mtg-utils/ -k xmage`. One test counts that every piece has its row.

**When it counts.** At 95% the same of twenty or more; under twenty, read them all. Where no card
shows it (none that both read) it is registered with `unproven=True`: `compare` leaves it out and a
draft says so.

A piece is never fitted to our record against the card: then the two would agree in our mistakes.
