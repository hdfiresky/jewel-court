class_name LudoLayout
extends RefCounted
## Board coordinates for a 15x15 ludo cross.
## Cells are (column, row) with row 0 at the north edge of the board texture.
## World space is metres on the board top: x to the east, z to the south.

const CELL := 0.44
const TRACK_LEN := 52
const TRACK := [
	Vector2i(0, 6), Vector2i(1, 6), Vector2i(2, 6), Vector2i(3, 6), Vector2i(4, 6), Vector2i(5, 6),
	Vector2i(6, 5), Vector2i(6, 4), Vector2i(6, 3), Vector2i(6, 2), Vector2i(6, 1), Vector2i(6, 0),
	Vector2i(7, 0),
	Vector2i(8, 0), Vector2i(8, 1), Vector2i(8, 2), Vector2i(8, 3), Vector2i(8, 4), Vector2i(8, 5),
	Vector2i(9, 6), Vector2i(10, 6), Vector2i(11, 6), Vector2i(12, 6), Vector2i(13, 6), Vector2i(14, 6),
	Vector2i(14, 7),
	Vector2i(14, 8), Vector2i(13, 8), Vector2i(12, 8), Vector2i(11, 8), Vector2i(10, 8), Vector2i(9, 8),
	Vector2i(8, 9), Vector2i(8, 10), Vector2i(8, 11), Vector2i(8, 12), Vector2i(8, 13), Vector2i(8, 14),
	Vector2i(7, 14),
	Vector2i(6, 14), Vector2i(6, 13), Vector2i(6, 12), Vector2i(6, 11), Vector2i(6, 10), Vector2i(6, 9),
	Vector2i(5, 8), Vector2i(4, 8), Vector2i(3, 8), Vector2i(2, 8), Vector2i(1, 8), Vector2i(0, 8),
	Vector2i(0, 7),
]
const START_INDEX := [1, 14, 27, 40]
const STAR_INDEX := [9, 22, 35, 48]
const HOME_CELLS := [
	[Vector2i(1, 7), Vector2i(2, 7), Vector2i(3, 7), Vector2i(4, 7), Vector2i(5, 7)],
	[Vector2i(7, 1), Vector2i(7, 2), Vector2i(7, 3), Vector2i(7, 4), Vector2i(7, 5)],
	[Vector2i(13, 7), Vector2i(12, 7), Vector2i(11, 7), Vector2i(10, 7), Vector2i(9, 7)],
	[Vector2i(7, 13), Vector2i(7, 12), Vector2i(7, 11), Vector2i(7, 10), Vector2i(7, 9)],
]
const BASE_SLOTS := [
	[Vector2(1, 1), Vector2(4, 1), Vector2(1, 4), Vector2(4, 4)],
	[Vector2(10, 1), Vector2(13, 1), Vector2(10, 4), Vector2(13, 4)],
	[Vector2(10, 10), Vector2(13, 10), Vector2(10, 13), Vector2(13, 13)],
	[Vector2(1, 10), Vector2(4, 10), Vector2(1, 13), Vector2(4, 13)],
]
## Which way each house's goal cluster points, in board (x, z).
const GOAL_DIR := [Vector2(-1, 0), Vector2(0, -1), Vector2(1, 0), Vector2(0, 1)]

const HOUSES := [
	{
		"key": "emerald", "name": "Emerald", "title": "House of Emerald",
		"color": Color("#2fcf9d"), "deep": Color("#0a3a2c"), "pale": Color("#c9ffe9"),
		"ink": Color("#062018"),
	},
	{
		"key": "ruby", "name": "Ruby", "title": "House of Ruby",
		"color": Color("#e35570"), "deep": Color("#3d101b"), "pale": Color("#ffc9d5"),
		"ink": Color("#24060c"),
	},
	{
		"key": "amber", "name": "Amber", "title": "House of Amber",
		"color": Color("#f0b64f"), "deep": Color("#3b2507"), "pale": Color("#ffe9bd"),
		"ink": Color("#241603"),
	},
	{
		"key": "lapis", "name": "Lapis", "title": "House of Lapis",
		"color": Color("#5b8cf0"), "deep": Color("#111f3f"), "pale": Color("#d0ddff"),
		"ink": Color("#070f24"),
	},
]

const TOKEN_Y := 0.012
const GOAL_Y := 0.115


static func cell_world(cell: Vector2) -> Vector3:
	return Vector3((cell.x - 7.0) * CELL, TOKEN_Y, (cell.y - 7.0) * CELL)


static func cell_world_lift(cell: Vector2, lift: float) -> Vector3:
	var p := cell_world(cell)
	p.y = lift
	return p


static func track_cell(index: int) -> Vector2i:
	return TRACK[posmod(index, TRACK_LEN)]


static func track_index(player: int, progress: int) -> int:
	return posmod(START_INDEX[player] + progress, TRACK_LEN)


static func is_safe_index(index: int) -> bool:
	return START_INDEX.has(index) or STAR_INDEX.has(index)


static func base_slot(player: int, slot: int) -> Vector3:
	return cell_world(BASE_SLOTS[player][slot])


static func goal_slot(player: int, slot: int) -> Vector3:
	# the four finished gems of a house hover in an arc around the heartstone
	var d: Vector2 = GOAL_DIR[player]
	var base := atan2(d.y, d.x)
	var angle := base + deg_to_rad(-33.0 + 22.0 * slot)
	return Vector3(cos(angle) * 0.72, 0.30, sin(angle) * 0.72)


static func progress_cell(player: int, progress: int) -> Vector2:
	if progress < 0:
		return BASE_SLOTS[player][0]
	if progress <= 50:
		return Vector2(track_cell(track_index(player, progress)))
	return Vector2(HOME_CELLS[player][mini(progress - 51, 4)])


static func progress_world(player: int, progress: int) -> Vector3:
	match progress:
		-1:
			return base_slot(player, 0)
		56:
			return goal_slot(player, 0)
		_:
			if progress <= 50:
				return cell_world(Vector2(track_cell(track_index(player, progress))))
			return cell_world(Vector2(HOME_CELLS[player][progress - 51]))
