class_name Dice
extends RefCounted
## The court's die: a d6 with a short memory.
##
## It stays close to fair, but it leans toward a house the board has been cruel to.
## A player with every fighter still in the yard is waiting on a six and nothing
## else, so the six surfaces sooner the longer that wait runs. A player who has
## been rolling dead numbers gets a little weight moved to the high half. The lean
## is capped, it disappears the moment it pays off, and every house gets the same
## treatment, so the balance is symmetric - it removes runs of bad luck rather than
## handing anyone an edge. Every face stays possible on every roll.

const FACE_COUNT := 6
## Chance of a six while every fighter is still in the yard, by consecutive misses.
const STUCK_SIX := [1.0 / 6.0, 0.22, 0.28, 0.36, 0.44, 0.52]
## Each dead roll (1 or 2) adds this much weight to the high half.
const LOW_LIFT := 0.030
## Each turn without a six adds this much weight to the high half.
const DROUGHT_LIFT := 0.010
## No single face moves further than this from fair.
const MAX_LIFT := 0.045

var _dry := [0, 0, 0, 0]
var _low := [0, 0, 0, 0]


func reset() -> void:
	for p in 4:
		_dry[p] = 0
		_low[p] = 0


## Chance of each face 1..6 for this house, given whether it is stuck in its yard.
func weights(player: int, stuck: bool) -> Array:
	if stuck:
		var six: float = STUCK_SIX[mini(_dry[player], STUCK_SIX.size() - 1)]
		var rest := (1.0 - six) / float(FACE_COUNT - 1)
		return [rest, rest, rest, rest, rest, six]
	var lift: float = clampf(LOW_LIFT * _low[player] + DROUGHT_LIFT * _dry[player],
		0.0, MAX_LIFT)
	var low := 1.0 / float(FACE_COUNT) - lift
	var high := 1.0 / float(FACE_COUNT) + lift
	return [low, low, low, high, high, high]


func roll(rng: RandomNumberGenerator, player: int, stuck: bool) -> int:
	var w := weights(player, stuck)
	var total := 0.0
	for weight in w:
		total += weight
	var pick := rng.randf() * total
	var face := FACE_COUNT
	for i in FACE_COUNT:
		pick -= w[i]
		if pick <= 0.0:
			face = i + 1
			break
	_note(player, face)
	return face


func _note(player: int, face: int) -> void:
	if face == FACE_COUNT:
		_dry[player] = 0
	else:
		_dry[player] += 1
	if face <= 2:
		_low[player] += 1
	else:
		_low[player] = 0
