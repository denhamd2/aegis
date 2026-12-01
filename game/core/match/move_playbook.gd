class_name MovePlaybook
extends RefCounted
## Where a move belongs in the story of a match, and how often it may be seen
## in one (the owner, 19 Oct: "lots of repetition of moves between Roman and
## Cody ... the flow of the match has to make logical sense";
## gauntlet/refs/ff_ai_flow.md).
##
## Measured before this (flow_probe --moves 1, Roman v Cody, seed 1): the
## Brainbuster at 10 s, 20 s and 39 s, the Sit-Out Powerbomb eleven times,
## the Bionic Elbow 44 times. A televised match saves its biggest moves for
## late and shows each of them once; the slams of the middle a couple of
## times; only the strikes come round again and again.
##
## Read by WrestlerController._pick_tier_move() for the AI. Presentation of
## the story, not the rules: a man on the controller picks from his whole
## tier, and anything the story has run out of still beats throwing nothing.

## The earliest part of the match a move belongs to (MatchFlow.story_place):
## the opening, the middle (the heat and the hope), or the stretch run.
enum Place { BASIC, MID, LATE }

## Moves whose place or allowance is not the one their name gives them.
## [place, uses a match; 0 is unlimited].
const OVERRIDES := {
	# The owner (2 Nov, AI vs AI): "too many repeating moves, especially
	# suplexes". Measured over four seeded No Holds Barred matches, the
	# vertical suplex was the most-thrown move for both men (Roman 10, Cody
	# 7): every grapple was allowed three a match. Two now; the body slam the
	# same.
	&"power_bodyslam": [Place.BASIC, 2],
	&"ff_powerbomb_1": [Place.MID, 1],
	&"ff_spinebuster_5": [Place.MID, 1],
	&"ff_chokeslam_1": [Place.MID, 1],
	# Luchasaurus's signature as well as his special: Roman's big power move
	# of the middle, beside the powerbomb. Left a stretch-run special, two
	# tallied matches drew 15 power moves from Roman and never this one.
	&"ff_fireman_carry_bomb_2": [Place.MID, 1],
	# Jericho's and Christian's signatures, not their specials: Cody's in the
	# middle of the match, once each.
	&"ff_code_breaker_1": [Place.MID, 1],
	&"ff_inverted_ddt_1": [Place.MID, 1],
	# Brian Cage's signature: Roman's corner move of the middle, once.
	&"ff_buckle_bomb": [Place.MID, 1],
	# Kenny's running V-Trigger is his staple, not a stretch-run special:
	# from the middle of the match, twice.
	&"ff_running_v_trigger_3": [Place.MID, 2],
	# His snap dragons are suplexes of the middle, not stretch-run specials:
	# left on the library's default (the stretch run, once), the bridging one
	# never came up in two tallied matches.
	&"ff_snap_dragon_suplex_2": [Place.MID, 2],
	&"ff_snap_dragon_suplex_3": [Place.MID, 1],
	# His standing V-Trigger and the powerbomb combo share that signature
	# draw since 1 Dec (gauntlet/refs/kenny_moveset.md). Left on the default
	# (the stretch run, once), the story offered only the snap dragons until
	# late: over nine seeded Kenny v Cody matches the standing V-Trigger fell
	# from 9 to 1 and the combo from 5 to 0. The knee is his staple, like the
	# running one; the combo is a Fight Forever signature, like the dragons.
	&"ff_v_trigger_1": [Place.MID, 2],
	&"ff_powerbomb_v_trigger_combo": [Place.MID, 1],
}


static func _entry(move: MoveDef) -> Array:
	if move == null:
		return [Place.BASIC, 0]
	var id := move.animation_pair_id
	if OVERRIDES.has(id):
		return OVERRIDES[id]
	var s := String(id)
	if s.begins_with("strike_") or s.begins_with("ground_"):
		return [Place.BASIC, 0]
	if s.begins_with("grapple_"):
		return [Place.BASIC, 2]
	if s.begins_with("running_"):
		return [Place.BASIC, 2]
	if s.begins_with("power_"):
		return [Place.MID, 2]
	if s.begins_with("signature_"):
		return [Place.MID, 2]
	if s.begins_with("finisher_"):
		return [Place.LATE, 0]
	if s.begins_with("ff_"):
		# The library's specials: the big moves of the stretch run.
		return [Place.LATE, 1]
	return [Place.BASIC, 0]


## The earliest place in the match `move` belongs (Place).
static func place_of(move: MoveDef) -> int:
	return int(_entry(move)[0])


## How many times a match `move` may be thrown; 0 is no limit.
static func max_uses(move: MoveDef) -> int:
	return int(_entry(move)[1])


## Strikes/ground work may form deliberate strings. Throws and running moves
## keep a separate recent history even while those strings are being worked.
static func is_big_offence(move: MoveDef) -> bool:
	var id := String(move.animation_pair_id)
	return not (id.begins_with("strike_") or id.begins_with("ground_") or id.begins_with("chain_"))


## Families share a longer, soft penalty; different suplex variants should
## not circumvent repeat protection. Unknown moves retain their own identity.
static func family_of(move: MoveDef) -> StringName:
	var id := String(move.animation_pair_id)
	for word in ["suplex", "brainbuster", "snap_dragon"]:
		if word in id:
			return &"suplex"
	for word in ["powerbomb", "driver", "bomb"]:
		if word in id:
			return &"driver_bomb"
	for word in ["slam", "samoan_drop", "spinebuster"]:
		if word in id:
			return &"slam"
	for word in ["ddt", "neckbreaker", "cross_rhodes"]:
		if word in id:
			return &"neck_drop"
	return move.animation_pair_id
