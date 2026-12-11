extends Node
## Music and one-shots. Autoloaded as `Sound`.

const SFX_NAMES := ["hop", "select", "capture", "goal", "roll", "land", "turn", "win", "ui", "invalid", "extra"]
const SAVE_PATH := "user://jewel_court.cfg"
const MUSIC_DB := -13.0

var _players: Array[AudioStreamPlayer] = []
var _streams := {}
var _music: AudioStreamPlayer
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
		_music.volume_db = MUSIC_DB
		add_child(_music)
		_music.play()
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
