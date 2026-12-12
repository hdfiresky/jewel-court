extends SceneTree
## Rules, layout and AI soak tests.  godot --headless --path . --script res://tests/run_tests.gd

var passed := 0
var failed := 0


func check(ok: bool, label: String, detail: String = "") -> void:
	if ok:
		passed += 1
	else:
		failed += 1
		printerr("FAIL  ", label, "  ", detail)


func _init() -> void:
	test_layout()
	test_opening()
	test_entry()
	test_capture_and_safe()
	test_crowded_cells()
	test_goal_and_win()
	test_seat_order()
	test_two_house_game()
	test_clone()
	test_ai_games()
	test_dice()
	print("rules: %d passed, %d failed" % [passed, failed])
	quit(1 if failed else 0)


func test_layout() -> void:
	check(LudoLayout.TRACK.size() == 52, "track has 52 cells")
	var seen := {}
	for c in LudoLayout.TRACK:
		check(not seen.has(c), "track cell unique %s" % c, str(c))
		seen[c] = true
	var orth := 0
	var diag := 0
	for i in 52:
		var a: Vector2i = LudoLayout.TRACK[i]
		var b: Vector2i = LudoLayout.TRACK[(i + 1) % 52]
		var d := (a - b).abs()
		var man := d.x + d.y
		if man == 1:
			orth += 1
		elif man == 2 and d.x == 1 and d.y == 1:
			diag += 1
		else:
			check(false, "track gap at %d" % i, "%s -> %s" % [a, b])
	check(orth == 48 and diag == 4, "track is a ring (48 straight, 4 corner cuts)", "%d / %d" % [orth, diag])
	check(LudoLayout.is_safe_index(1) and LudoLayout.is_safe_index(9), "start and star are safe")
	check(not LudoLayout.is_safe_index(2), "plain cell is not safe")
	for p in 4:
		for q in 4:
			if p != q:
				check(LudoLayout.START_INDEX[p] != LudoLayout.START_INDEX[q], "distinct starts")
		check(LudoLayout.HOME_CELLS[p].size() == 5, "five home cells")
		# home lane must not collide with the circuit
		for hc in LudoLayout.HOME_CELLS[p]:
			check(not seen.has(hc), "home lane clear of track", str(hc))
		# and must line up with the cell before the centre



func test_opening() -> void:
	var r := LudoRules.new()
	check(r.tokens.size() == 4 and r.tokens[0].size() == 4, "four houses of four")
	check(r.legal_moves(0, 5).is_empty(), "cannot leave the yard on 5")
	check(r.legal_moves(0, 6) == [0, 1, 2, 3], "six releases every token")
	var e := r.apply_move(0, 2, 6)
	check(e["to"] == 0 and e["yard"], "yard entry lands on progress 0")
	check(r.token_progress(0, 2) == 0, "token stored at start")
	check(LudoLayout.track_index(0, 0) == 1, "emerald start is cell 1")
	check(r.legal_moves(0, 6).size() == 4, "three in the yard plus the runner")


func test_entry() -> void:
	var r := LudoRules.new()
	r.tokens[0][0] = 49
	check(r.legal_moves(0, 1).has(0), "step onto 50")
	check(not r.legal_moves(0, 8).has(0), "cannot leap past the goal")
	var e := r.apply_move(0, 0, 1)
	check(e["to"] == 50, "progress 50 is the last circuit cell")

	e = r.apply_move(0, 0, 6)
	check(e["to"] == 56, "51..55 home lane, 56 heartstone")


func test_capture_and_safe() -> void:
	var r := LudoRules.new()
	r.tokens[0][0] = 10
	# an opponent 11 steps into their own circuit
	r.tokens[1][0] = 0
	var idx := LudoLayout.track_index(1, 0)
	var own_target := LudoLayout.track_index(0, 11)
	r.tokens[1][0] = -1
	# place ruby exactly where emerald lands
	var steps_ahead := posmod(own_target - LudoLayout.START_INDEX[1], 52)
	r.tokens[1][0] = steps_ahead
	check(not r.is_safe(0, 11), "target is an open cell")
	var e := r.apply_move(0, 0, 1)
	check(e["captured"].size() == 1, "landing on a rival captures it")
	check(r.token_progress(1, 0) == -1, "captured token returns to the yard")
	check(r.captures[0] == 1, "capture recorded")

	var s := LudoRules.new()
	var safe_idx := LudoLayout.STAR_INDEX[0]
	var safe_steps := posmod(safe_idx - LudoLayout.START_INDEX[0], 52)
	s.tokens[0][0] = safe_steps - 1
	s.tokens[1][0] = posmod(safe_idx - LudoLayout.START_INDEX[1], 52)
	var ev := s.apply_move(0, 0, 1)
	check(ev["captured"].is_empty(), "star cells are safe")
	check(s.token_progress(1, 0) >= 0, "rival survives on a star")

	var y := LudoRules.new()
	var start_one := LudoLayout.START_INDEX[1]
	var own_start := LudoLayout.START_INDEX[0]
	# both starts are safe: put ruby on emerald's start
	y.tokens[1][0] = posmod(own_start - start_one, 52)
	y.tokens[0][0] = 6
	var entry := y.apply_move(0, 0, 1)
	check(entry["captured"].is_empty(), "start squares cannot be captured on")


func test_crowded_cells() -> void:
	# a star holds every gem of every house and captures nobody
	var idx: int = LudoLayout.STAR_INDEX[0]
	var safe := LudoRules.new()
	for p in 4:
		var prog := posmod(idx - LudoLayout.START_INDEX[p], 52)
		for t in 3:
			safe.tokens[p][t] = prog
		safe.tokens[p][3] = prog - 1
	var ev := safe.apply_move(0, 3, 1)
	check(ev["captured"].is_empty(), "a full star captures nobody", str(ev["captured"]))
	check(safe.captures == [0, 0, 0, 0], "a full star records no captures")
	for p in 4:
		var prog2 := posmod(idx - LudoLayout.START_INDEX[p], 52)
		for t in 3:
			check(safe.token_progress(p, t) == prog2, "a full star keeps every gem", "%d/%d" % [p, t])
	check(safe.token_progress(0, 3) == posmod(idx - LudoLayout.START_INDEX[0], 52), "lander joins the star")

	# an open cell gives up every rival on it, and only rivals
	var open_idx := 2
	var open := LudoRules.new()
	for p in [1, 2, 3]:
		var prog := posmod(open_idx - LudoLayout.START_INDEX[p], 52)
		for t in 4:
			open.tokens[p][t] = prog
	var own := posmod(open_idx - LudoLayout.START_INDEX[0], 52)
	open.tokens[0][2] = own
	open.tokens[0][3] = own - 1
	var kill := open.apply_move(0, 3, 1)
	check(kill["captured"].size() == 12, "an open pile of rivals is taken whole", str(kill["captured"].size()))
	check(open.captures[0] == 12, "twelve captures counted")
	check(open.token_progress(0, 2) == own, "same house is never captured")
	check(open.token_progress(0, 3) == own, "the attacker lands")
	for p in [1, 2, 3]:
		for t in 4:
			check(open.token_progress(p, t) == -1, "rival sent home", "%d/%d" % [p, t])

	# same house may share an open cell without a fight
	var stack := LudoRules.new()
	stack.tokens[0][0] = 20
	stack.tokens[0][1] = 20
	stack.tokens[0][2] = 20
	stack.tokens[0][3] = 19
	var share := stack.apply_move(0, 3, 1)
	check(share["to"] == 20 and share["captured"].is_empty(), "own gems share an open cell in peace", str(share))
	check(stack.token_progress(0, 0) == 20 and stack.token_progress(0, 1) == 20, "the stack is intact")
	check(not stack.is_safe(0, 20), "the shared cell really is open")


func test_goal_and_win() -> void:
	var r := LudoRules.new()
	r.tokens[0][3] = 55
	check(r.legal_moves(0, 1).has(3), "exact roll reaches home")
	check(not r.legal_moves(0, 2).has(3), "overshoot is not a move")
	r.tokens[0][0] = 56
	r.tokens[0][1] = 56
	r.tokens[0][2] = 56
	r.finished[0] = 3
	var e := r.apply_move(0, 3, 1)
	check(e["goal"], "goal event")
	check(r.finished[0] == 4, "all four home")
	check(r.winner == 0, "house wins")

	var w := LudoRules.new()
	w.tokens[2][0] = 56
	w.tokens[2][1] = 56
	w.tokens[2][2] = 56
	w.finished[2] = 3
	w.tokens[2][3] = 55
	w.apply_move(2, 3, 1)
	check(w.winner == 2, "winner recorded")


## Two houses play the same circuit as four: the empty thrones never take a turn
## and never hold a fighter that can be taken.
func test_seat_order() -> void:
	var r := LudoRules.new()
	check(r.active == [0, 1, 2, 3], "a fresh court seats all four houses")
	r.set_active([0, 2])
	check(r.active == [0, 2], "two thrones keep their clockwise order")
	r.reset()
	check(r.current == 0, "the first throne opens")
	r.advance()
	check(r.current == 2, "the turn skips the empty thrones")
	r.advance()
	check(r.current == 0, "the turn comes back round")
	r.set_active([2, 0, 2])
	check(r.active == [0, 2], "thrones are deduped")
	r.set_active([1, 3])
	check(r.current == 1, "a turn outside the seats moves to the first throne")
	r.advance()
	check(r.current == 3, "ruby hands on to lapis")
	r.advance()
	check(r.current == 1, "lapis hands back to ruby")

	# an empty throne holds no fighter, so nothing can be taken from it
	var two := LudoRules.new()
	two.set_active([1, 3])
	two.reset()
	two.tokens[1][0] = 10
	two.tokens[3][0] = 37
	two.tokens[0][0] = 24
	check(LudoLayout.track_index(1, 11) == LudoLayout.track_index(3, 37), "the setup shares a cell")
	var ev := two.apply_move(1, 0, 1)
	check(ev["captured"].size() == 1, "only houses in play are taken", str(ev["captured"]))
	check(two.captures[1] == 1, "one capture counted")
	check(two.token_progress(0, 0) == 24, "the empty throne keeps its fighter in the box")

	var four := LudoRules.new()
	four.tokens[1][0] = 10
	four.tokens[3][0] = 37
	four.tokens[0][0] = 24
	check(four.apply_move(1, 0, 1)["captured"].size() == 2, "the full court takes both rivals")


func test_two_house_game() -> void:
	var ai := LudoAi.new(11)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	for game in 3:
		var r := LudoRules.new()
		r.set_active([0, 2])
		r.reset()
		var guard := 0
		while r.winner < 0 and guard < 4000:
			guard += 1
			var p := r.current
			var roll := rng.randi_range(1, 6)
			r.rolls += 1
			var moves := r.legal_moves(p, roll)
			if moves.is_empty():
				r.advance()
				continue
			var ev := r.apply_move(p, ai.choose(r, p, roll), roll)
			if r.winner >= 0:
				break
			if roll != 6 and ev["captured"].is_empty() and not ev["goal"]:
				r.advance()
		check(r.winner in [0, 2], "a two-throne match is won by one of its houses", str(r.winner))
		check(guard < 4000, "a two-throne match finishes", "guard=%d" % guard)
		for p in [1, 3]:
			for t in 4:
				check(r.token_progress(p, t) == -1, "a house out of play never moves", "%d/%d" % [p, t])


func test_clone() -> void:
	var r := LudoRules.new()
	r.tokens[0][0] = 12
	var c := r.clone()
	c.apply_move(0, 0, 3)
	check(r.token_progress(0, 0) == 12, "clone does not mutate the original")
	check(c.token_progress(0, 0) == 15, "clone advances")


func test_ai_games() -> void:
	var ai := LudoAi.new(7)
	var rng := RandomNumberGenerator.new()
	rng.seed = 99
	var wins := [0, 0, 0, 0]
	var max_rolls := 0
	for game in 12:
		var rules := LudoRules.new()
		var streak := 0
		var guard := 0
		while rules.winner < 0 and guard < 3200:
			guard += 1
			var roll := rng.randi_range(1, 6)
			rules.rolls += 1
			if roll == 6:
				streak += 1
			else:
				streak = 0
			if streak == 3:
				streak = 0
				rules.current = (rules.current + 1) % 4
				continue
			var p := rules.current
			var moves := rules.legal_moves(p, roll)
			if moves.is_empty():
				streak = 0
				rules.current = (p + 1) % 4
				continue
			var pick := ai.choose(rules, p, roll)
			check(moves.has(pick), "AI picks a legal token", str(pick))
			var ev := rules.apply_move(p, pick, roll)
			if rules.winner >= 0:
				break
			var extra: bool = roll == 6 or not ev["captured"].is_empty() or ev["goal"]
			if not extra:
				streak = 0
				rules.current = (p + 1) % 4
		check(rules.winner >= 0, "simulated game %d finishes" % game, "guard=%d" % guard)
		if rules.winner >= 0:
			wins[rules.winner] += 1
		max_rolls = maxi(max_rolls, rules.rolls)
		for p in 4:
			for t in 4:
				var v := rules.token_progress(p, t)
				check(v >= -1 and v <= 56, "token progress in range", str(v))
	print("  sim wins by house: ", wins, "  longest game: ", max_rolls, " rolls")

func test_dice() -> void:
	var fresh := Dice.new()
	var w := fresh.weights(0, false)
	var sum := 0.0
	for x in w:
		sum += x
	check(absf(sum - 1.0) < 0.0001, "fair die weights sum to one", str(sum))

	var stuck := Dice.new()
	check(absf(stuck.weights(0, true)[5] - 1.0 / 6.0) < 0.0001,
		"a yard-bound house is fair on its first roll")
	for i in 4:
		stuck._note(0, 3)
	var w4 := stuck.weights(0, true)
	check(w4[5] > 0.4, "the six rises after four misses in the yard", str(w4[5]))
	var sum4 := 0.0
	for x in w4:
		sum4 += x
	check(absf(sum4 - 1.0) < 0.0001, "stuck weights still sum to one", str(sum4))
	check(w4[5] < 0.6, "the six stays a chance, not a promise", str(w4[5]))

	var worn := Dice.new()
	for i in 40:
		worn._note(0, 1)
	var wd := worn.weights(0, false)
	check(wd[0] > 0.05, "low faces keep a real chance", str(wd[0]))
	check(wd[5] < 1.0 / 6.0 + Dice.MAX_LIFT + 0.0001, "high faces stay near fair", str(wd[5]))

	var a := Dice.new()
	var b := Dice.new()
	var ra := RandomNumberGenerator.new()
	var rb := RandomNumberGenerator.new()
	ra.seed = 12345
	rb.seed = 12345
	var same := true
	for i in 200:
		if a.roll(ra, 0, i % 7 == 0) != b.roll(rb, 0, i % 7 == 0):
			same = false
			break
	check(same, "the balanced die replays from a seed")

	var rng := RandomNumberGenerator.new()
	rng.seed = 99
	var trials := 400
	var total := 0
	for trial in trials:
		var trial_dice := Dice.new()
		var guard := 0
		while guard < 60:
			guard += 1
			if trial_dice.roll(rng, 0, true) == 6:
				break
		total += guard
	var mean := float(total) / trials
	print("  yard-bound mean rolls to a six: ", snappedf(mean, 0.01))
	check(mean < 4.5, "a yard-bound house escapes in under 4.5 rolls", str(mean))
