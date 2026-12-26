class_name HudAtlas
extends RefCounted

const ATLAS_PNG := "res://assets/ui/hud_icons_atlas.png"
const ATLAS_JSON := "res://assets/ui/hud_icons_atlas.json"

static var _initialized: bool = false
static var _atlas_tex: Texture2D = null
static var _regions: Dictionary = {}
static var _cache: Dictionary = {}


static func _ensure_loaded() -> void:
	if _initialized:
		return
	_initialized = true
	if ResourceLoader.exists(ATLAS_PNG) and FileAccess.file_exists(ATLAS_JSON):
		_atlas_tex = load(ATLAS_PNG) as Texture2D
		var fa := FileAccess.open(ATLAS_JSON, FileAccess.READ)
		if fa != null:
			var parsed = JSON.parse_string(fa.get_as_text())
			fa.close()
			if parsed is Dictionary:
				_regions = parsed


static func get_icon(filename: String) -> Texture2D:
	_ensure_loaded()
	if _cache.has(filename):
		return _cache[filename] as Texture2D
	if _atlas_tex != null and _regions.has(filename):
		var r: Array = _regions[filename]
		if r.size() == 4:
			var at := AtlasTexture.new()
			at.atlas = _atlas_tex
			at.region = Rect2(float(r[0]), float(r[1]), float(r[2]), float(r[3]))
			at.filter_clip = true
			_cache[filename] = at
			return at
	var full_path := "res://assets/ui/" + filename
	var fb: Texture2D = load(full_path) as Texture2D if ResourceLoader.exists(full_path) else null
	_cache[filename] = fb
	return fb


static func clear_cache() -> void:
	_cache.clear()
	_regions.clear()
	_atlas_tex = null
	_initialized = false


static func make_chrome_bake_layer(parent: Control, sz: Vector2, draw_cb: Callable) -> Control:
	if DisplayServer.get_name() == "headless":
		return null
	var vp := SubViewport.new()
	vp.size = Vector2i(maxi(1, int(ceilf(sz.x))), maxi(1, int(ceilf(sz.y))))
	vp.transparent_bg = true
	vp.disable_3d = true
	vp.handle_input_locally = false
	vp.gui_disable_input = true
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	var canvas := _ChromeBakeCanvas.new()
	canvas.size = sz
	canvas.draw_cb = draw_cb
	vp.add_child(canvas)
	parent.add_child(vp)

	var rect := TextureRect.new()
	rect.name = "BakedChromeLayer"
	rect.texture = vp.get_texture()
	rect.position = Vector2.ZERO
	rect.size = sz
	rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	rect.stretch_mode = TextureRect.STRETCH_SCALE
	rect.show_behind_parent = true
	rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(rect)
	parent.move_child(rect, 0)
	return rect


class _ChromeBakeCanvas extends Control:
	var draw_cb: Callable = Callable()

	func _draw() -> void:
		if draw_cb.is_valid():
			draw_cb.call(self)
