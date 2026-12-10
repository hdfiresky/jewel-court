class_name LudoRules
extends RefCounted
## Four houses, four tokens each, the classic 52-cell circuit.
##
## A token's `progress` runs -1 (in the yard) then 0..50 on the circuit,
## 51..55 in its own home lane, and 56 on the heartstone.

const PLAYERS := 4
const TOKENS := 4
const TRACK_STEPS := 51
const GOAL := 56
const YARD := -1

var tokens: Array = []
var current := 0
var six_streak := 0
var winner := -1
var rolls := 0
var captures := [0, 0, 0, 0]
var finished := [0, 0, 0, 0]


func _init() -> void:
	reset()


func reset() -> void:
	tokens = []
	for p in PLAYERS:
		tokens.append([YARD, YARD, YARD, YARD])
	current = 0
	six_streak = 0
	winner = -1
	rolls = 0
	captures = [0, 0, 0, 0]
	finished = [0, 0, 0, 0]


func clone() -> LudoRules:
	var r := LudoRules.new()
	r.tokens = []
	for p in PLAYERS:
		r.tokens.append(tokens[p].duplicate())
	r.current = current
	r.six_streak = six_streak
	r.winner = winner
	r.rolls = rolls
	r.captures = captures.duplicate()
	r.finished = finished.duplicate()
	return r


func token_progress(player: int, token: int) -> int:
	return int(tokens[player][token])


func yard_count(player: int) -> int:
	var n := 0
	for t in TOKENS:
		if int(tokens[player][t]) == YARD:
			n += 1
	return n


func home_count(player: int) -> int:
	return finished[player]


func legal_moves(player: int, roll: int) -> Array[int]:
	var out: Array[int] = []
	for t in TOKENS:
		var pos := int(tokens[player][t])
		if pos == GOAL:
			continue
		if pos == YARD:
			if roll == 6:
				out.append(t)
		elif pos + roll <= GOAL:
			out.append(t)
	return out


func cell_of(player: int, progress: int) -> int:
	if progress < 0 or progress > 50:
		return -1
	return LudoLayout.track_index(player, progress)


func is_safe(player: int, progress: int) -> bool:
	if progress < 0 or progress > 50:
		return true
	return LudoLayout.is_safe_index(LudoLayout.track_index(player, progress))


func would_capture(player: int, token: int, roll: int) -> Array:
	var pos := int(tokens[player][token])
	if pos < 0:
		return []
	var to := 0 if pos < 0 else pos + roll
	if to > 50:
		return []
	var idx := LudoLayout.track_index(player, to)
	if LudoLayout.is_safe_index(idx):
		return []
	var hits := []
	for op in PLAYERS:
		if op == player:
			continue
		for ot in TOKENS:
			var opp := int(tokens[op][ot])
			if opp >= 0 and opp <= 50 and LudoLayout.track_index(op, opp) == idx:
				hits.append({"player": op, "token": ot})
	return hits


func apply_move(player: int, token: int, roll: int) -> Dictionary:
	var from := int(tokens[player][token])
	var to := 0 if from < 0 else from + roll
	var steps: Array[int] = []
	if from < 0:
		steps.append(0)
	else:
		for s in range(from + 1, to + 1):
			steps.append(s)
	tokens[player][token] = to
	var captured := []
	if to <= 50:
		var idx := LudoLayout.track_index(player, to)
		if not LudoLayout.is_safe_index(idx):
			for op in PLAYERS:
				if op == player:
					continue
				for ot in TOKENS:
					var opp := int(tokens[op][ot])
					if opp >= 0 and opp <= 50 and LudoLayout.track_index(op, opp) == idx:
						captured.append({"player": op, "token": ot, "progress": opp})
						tokens[op][ot] = YARD
			captures[player] += captured.size()
	var goal := to == GOAL
	if goal:
		finished[player] += 1
	if finished[player] == TOKENS:
		winner = player
	return {
		"player": player,
		"token": token,
		"from": from,
		"to": to,
		"steps": steps,
		"captured": captured,
		"goal": goal,
		"yard": from < 0,
	}


func roll_result(player: int, roll: int) -> Dictionary:
	var moves := legal_moves(player, roll)
	var caps := {}
	for t in moves:
		caps[t] = would_capture(player, t, roll)
	return {
		"roll": roll,
		"moves": moves,
		"captures": caps,
	}


func board_signature() -> String:
	var parts := PackedStringArray()
	for p in PLAYERS:
		parts.append(",".join(tokens[p].map(func(v): return str(v))))
	return "|".join(parts)
