class_name LudoAi
extends RefCounted
## Each rival house has a temperament, so the four courts do not play alike.

const STYLES := [
	{"capture": 1.00, "risk": 1.00, "home": 1.00, "enter": 1.00},  # Emerald: measured
	{"capture": 1.45, "risk": 0.85, "home": 1.10, "enter": 0.85},  # Ruby: hunts
	{"capture": 0.80, "risk": 0.70, "home": 1.40, "enter": 1.20},  # Amber: races home
	{"capture": 0.95, "risk": 1.45, "home": 0.95, "enter": 1.00},  # Lapis: guards
]

var rng := RandomNumberGenerator.new()
var hesitate := 0.04


func _init(seed_value: int = 0) -> void:
	if seed_value == 0:
		rng.randomize()
	else:
		rng.seed = seed_value


func choose(rules: LudoRules, player: int, roll: int) -> int:
	var moves := rules.legal_moves(player, roll)
	if moves.is_empty():
		return -1
	if moves.size() == 1:
		return moves[0]
	# A rival occasionally plays a human-looking move.
	if rng.randf() < hesitate:
		return moves[rng.randi_range(0, moves.size() - 1)]
	var best := moves[0]
	var best_score := -INF
	for t in moves:
		var score := evaluate(rules, player, t, roll)
		score += rng.randf_range(0.0, 6.0)
		if score > best_score:
			best_score = score
			best = t
	return best


func evaluate(rules: LudoRules, player: int, token: int, roll: int) -> float:
	var style: Dictionary = STYLES[player]
	var sim := rules.clone()
	var from := sim.token_progress(player, token)
	var event := sim.apply_move(player, token, roll)
	var to: int = event["to"]
	var score := 0.0

	score += to * 1.25
	if from < 0:
		score += 95.0 * float(style["enter"])
	if event["goal"]:
		score += 760.0
	elif to >= LudoRules.TRACK_STEPS:
		score += 130.0 * float(style["home"])

	var hits: Array = event["captured"]
	if not hits.is_empty():
		score += 210.0 * float(style["capture"])
		for hit in hits:
			score += float(hit["progress"]) * 1.5

	if to <= 50:
		var idx := LudoLayout.track_index(player, to)
		var safe := LudoLayout.is_safe_index(idx)
		var threat := 0
		if not safe:
			threat = _threats(sim, player, idx)
		if safe:
			score += 62.0
		else:
			score -= float(threat) * 58.0 * float(style["risk"])
			if from >= 0 and rules.is_safe(player, from):
				score -= 24.0
		# Stepping out of reach of a hunter is worth something.
		if from >= 0 and not rules.is_safe(player, from):
			var old_idx := LudoLayout.track_index(player, from)
			var old_threat := _threats(rules, player, old_idx)
			if old_threat > 0 and threat == 0:
				score += 46.0
		# Sitting on a rival's start square is a trap waiting for a six.
		for op in LudoRules.PLAYERS:
			if op != player and idx == LudoLayout.START_INDEX[op]:
				score -= 18.0
	return score


func _threats(rules: LudoRules, player: int, idx: int) -> int:
	var n := 0
	for op in LudoRules.PLAYERS:
		if op == player:
			continue
		for ot in LudoRules.TOKENS:
			var opp := rules.token_progress(op, ot)
			if opp >= 0 and opp <= 50:
				var oi := LudoLayout.track_index(op, opp)
				var gap := posmod(idx - oi, LudoRules.TRACK_STEPS + 1)
				if gap >= 1 and gap <= 6:
					n += 1
	return n
