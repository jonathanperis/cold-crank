extends Node3D

@export var min_distance: float = 16.5
@export var max_distance: float = 120.0
@export var min_pitch_deg: float = 26.0
@export var max_pitch_deg: float = 80.0
@export var pan_speed: float = 42.0
@export var yaw_speed: float = 1.6

var zoom_t: float = 0.05
var yaw_rad: float = 0.55
var input_blocked: bool = false
var _dragging_yaw: bool = false

@onready var _camera: Camera3D = $Camera3D


func _ready() -> void:
	_apply_transform()


func _is_input_blocked() -> bool:
	if input_blocked:
		return true
	var vp := get_viewport()
	if vp != null:
		var focus := vp.gui_get_focus_owner()
		if focus is LineEdit or focus is TextEdit:
			return true
	return false


func _process(delta: float) -> void:
	if _is_input_blocked():
		_dragging_yaw = false
		return
	var pan := Vector2.ZERO
	if Input.is_key_pressed(KEY_W) or Input.is_key_pressed(KEY_UP):
		pan.y -= 1.0
	if Input.is_key_pressed(KEY_S) or Input.is_key_pressed(KEY_DOWN):
		pan.y += 1.0
	if Input.is_key_pressed(KEY_A) or Input.is_key_pressed(KEY_LEFT):
		pan.x -= 1.0
	if Input.is_key_pressed(KEY_D) or Input.is_key_pressed(KEY_RIGHT):
		pan.x += 1.0

	if pan.length_squared() > 0.0:
		pan = pan.normalized()
		var scale_factor := lerpf(0.65, 2.2, zoom_t)
		var right := Vector3(cos(yaw_rad), 0.0, -sin(yaw_rad))
		var forward := Vector3(sin(yaw_rad), 0.0, cos(yaw_rad))
		position += (right * pan.x + forward * pan.y) * pan_speed * scale_factor * delta

	var yaw_delta := 0.0
	if Input.is_key_pressed(KEY_Q):
		yaw_delta -= 1.0
	if Input.is_key_pressed(KEY_E):
		yaw_delta += 1.0
	if yaw_delta != 0.0:
		yaw_rad = fposmod(yaw_rad + yaw_delta * yaw_speed * delta, TAU)
		_apply_transform()


func _unhandled_input(event: InputEvent) -> void:
	if _is_input_blocked():
		_dragging_yaw = false
		return
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			set_zoom_t(zoom_t - 0.08)
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			set_zoom_t(zoom_t + 0.08)
		elif mb.button_index == MOUSE_BUTTON_MIDDLE:
			_dragging_yaw = mb.pressed
	elif event is InputEventMouseMotion and _dragging_yaw:
		var mm := event as InputEventMouseMotion
		yaw_rad = fposmod(yaw_rad - mm.relative.x * 0.008, TAU)
		_apply_transform()


func set_zoom_t(t: float) -> void:
	zoom_t = clampf(t, 0.0, 1.0)
	_apply_transform()


func get_pitch_deg() -> float:
	return lerpf(min_pitch_deg, max_pitch_deg, zoom_t)


func get_yaw_deg() -> float:
	return fposmod(rad_to_deg(yaw_rad), 360.0)


func set_yaw_rad(rad: float) -> void:
	yaw_rad = fposmod(rad, TAU)
	_apply_transform()


func screen_to_ground_pos(screen_pos: Vector2) -> Vector3:
	if _camera == null:
		return Vector3(position.x, 0.0, position.z)
	var origin := _camera.project_ray_origin(screen_pos)
	var dir := _camera.project_ray_normal(screen_pos)
	if absf(dir.y) < 0.0001:
		return Vector3(position.x, 0.0, position.z)
	var t := -origin.y / dir.y
	if t < 0.0:
		return Vector3(position.x, 0.0, position.z)
	var hit := origin + dir * t
	return Vector3(hit.x, 0.0, hit.z)


func screen_to_ground_tile(screen_pos: Vector2) -> Vector2i:
	var hit := screen_to_ground_pos(screen_pos)
	return Vector2i(int(floor(hit.x)), int(floor(hit.z)))


func _apply_transform() -> void:
	if _camera == null:
		return
	var dist := lerpf(min_distance, max_distance, zoom_t)
	var pitch_rad := deg_to_rad(get_pitch_deg())
	rotation = Vector3(0.0, yaw_rad, 0.0)
	_camera.position = Vector3(0.0, sin(pitch_rad) * dist, cos(pitch_rad) * dist)
	_camera.rotation = Vector3(-pitch_rad, 0.0, 0.0)
