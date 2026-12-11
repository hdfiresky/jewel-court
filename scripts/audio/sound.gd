extends Node
## Music and one-shots. Autoloaded as `Sound`.

const SFX_NAMES := ["hop", "select", "capture", "goal", "roll", "land", "turn", "win", "ui", "invalid", "extra"]
const SAVE_PATH := "user://jewel_court.cfg"
## One loop per house, in LudoLayout.HOUSES order.
const HOUSE_NAMES := ["emerald", "ruby", "amber", "lapis"]
const HOUSE_DB := -17.0
const MENU_DB := -13.0
const SILENT_DB := -60.0

var _players: Array[AudioStreamPlayer] = []
var _streams := {}
var _music: AudioStreamPlayer
var _house_player: AudioStreamPlayer
var _house_streams: Array = [null, null, null, null]
var _house_current := -1
var _music_fade: Tween
var _house_fade: Tween
var _next := 0
var _muted := false


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	for name in SFX_NAMES:
		var path := "res://assets/audio/sfx/%s.wav" % name
		if ResourceLoader.exists(path):
			_streams[name] = load(path)
	for i in 10:
		var p := AudioStreamPlayer.new()
		p.bus = "Master"
		add_child(p)
		_players.append(p)
	_music = AudioStreamPlayer.new()
	var stream = load("res://assets/audio/music_court.ogg")
	if stream:
		if stream is AudioStreamOggVorbis:
			stream.loop = true
		elif stream is AudioStreamWAV:
			stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
			stream.loop_end = int(stream.get_length() * stream.mix_rate)
		_music.stream = stream
		_music.volume_db = MENU_DB
		add_child(_music)
		_music.play()
	# the four house themes: a quiet loop each, crossfaded with the active turn
	for i in HOUSE_NAMES.size():
		var path := "res://assets/audio/music_%s.ogg" % HOUSE_NAMES[i]
		if not ResourceLoader.exists(path):
			continue
		var loop = load(path)
		if loop is AudioStreamOggVorbis:
			loop.loop = true
		_house_streams[i] = loop
	_house_player = AudioStreamPlayer.new()
	_house_player.volume_db = SILENT_DB
	add_child(_house_player)
	_load_settings()
	apply_mute()


func play(name: String, pitch := 1.0, db := 0.0, jitter := 0.015) -> void:
	if not _streams.has(name):
		return
	var p := _players[_next % _players.size()]
	_next += 1
	p.stream = _streams[name]
	p.pitch_scale = clampf(pitch * randf_range(1.0 - jitter, 1.0 + jitter), 0.3, 3.0)
	p.volume_db = db
	p.play()


## The active house sets the music. Changing houses at a turn boundary fades the old
### loop out and the new one in, so the court always sounds like whoever is throwing.
func play_house(p: int) -> void:
	if p < 0 or p > 3 or p == _house_current:
		return
	_house_current = p
	var stream = _house_streams[p]
	if stream == null:
		return
	if _house_fade:
		_house_fade.kill()
	if _house_player.playing:
		_house_fade = create_tween()
		_house_fade.tween_property(_house_player, "volume_db", SILENT_DB, 0.32)
		_house_fade.tween_callback(_start_house.bind(stream))
	else:
		_start_house(stream)


func _start_house(stream) -> void:
	_house_player.stream = stream
	_house_player.volume_db = SILENT_DB
	_house_player.play()
	if _house_fade:
		_house_fade.kill()
	_house_fade = create_tween()
	_house_fade.tween_property(_house_player, "volume_db", HOUSE_DB, 0.9)


## The title screen keeps the court theme; a match hands the music to the houses.
func set_menu(on: bool) -> void:
	if on:
		_house_current = -1
		if not _music.playing:
			_music.volume_db = SILENT_DB
			_music.play()
	else:
		_house_current = -1
	if _music_fade:
		_music_fade.kill()
	_music_fade = create_tween()
	_music_fade.tween_property(_music, "volume_db", MENU_DB if on else SILENT_DB, 0.8)
	if _house_fade:
		_house_fade.kill()
	if on:
		_house_fade = create_tween()
		_house_fade.tween_property(_house_player, "volume_db", SILENT_DB, 0.4)
		_house_fade.tween_callback(_house_player.stop)
	else:
		_house_fade = create_tween()
		_house_fade.tween_property(_house_player, "volume_db", SILENT_DB, 0.5)


func hop(index := 0) -> void:
	play("hop", 1.0 + float(index % 4) * 0.045, -9.0, 0.02)


func set_muted(v: bool) -> void:
	_muted = v
	apply_mute()
	var cfg := ConfigFile.new()
	cfg.set_value("audio", "muted", v)
	cfg.save(SAVE_PATH)


func is_muted() -> bool:
	return _muted


func apply_mute() -> void:
	AudioServer.set_bus_mute(0, _muted)


func _load_settings() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(SAVE_PATH) == OK:
		_muted = bool(cfg.get_value("audio", "muted", false))
