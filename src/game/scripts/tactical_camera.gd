extends Node3D

@export var min_distance: float = 16.5
@export var max_distance: float = 120.0
@export var min_pitch_deg: float = 26.0
@export var max_pitch_deg: float = 80.0
@export var pan_speed: float = 42.0
@export var yaw_speed: float = 1.6
@export var edge_pan_enabled: bool = true
@export var edge_pan_margin: float = 12.0
@export var world_bound: float = 512.0

var zoom_t: float = 0.05
var _target_zoom_t: float = 0.05
var yaw_rad: float = 0.55
var input_blocked: bool = false
var _dragging_yaw: bool = false

@onready var _camera: Camera3D = $Camera3D


func _ready() -> void:
	_target_zoom_t = zoom_t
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


func _input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_MIDDLE and not mb.pressed:
			_dragging_yaw = false


func _process(delta: float) -> void:
	if _is_input_blocked():
		_dragging_yaw = false
		return
	var ctrl_held := Input.is_key_pressed(KEY_CTRL) or Input.is_key_pressed(KEY_META)
	var pan := Vector2.ZERO
	if not ctrl_held:
		if Input.is_action_pressed("cam_pan_up"):
			pan.y -= 1.0
		if Input.is_action_pressed("cam_pan_down"):
			pan.y += 1.0
		if Input.is_action_pressed("cam_pan_left"):
			pan.x -= 1.0
		if Input.is_action_pressed("cam_pan_right"):
			pan.x += 1.0
	# Analog stick fine scaling for Steam Deck / Gamepad
	var jx := Input.get_joy_axis(0, JOY_AXIS_LEFT_X)
	var jy := Input.get_joy_axis(0, JOY_AXIS_LEFT_Y)
	if absf(jx) > 0.22 or absf(jy) > 0.22:
		pan += Vector2(jx, jy)

	if pan.length_squared() == 0.0 and edge_pan_enabled and not _dragging_yaw:
		var vp := get_viewport()
		if vp != null and DisplayServer.window_is_focused():
			var vp_size := vp.get_visible_rect().size
			var mp := vp.get_mouse_position()
			if mp.x >= 0.0 and mp.y >= 0.0 and mp.x <= vp_size.x and mp.y <= vp_size.y:
				if mp.x <= edge_pan_margin:
					pan.x -= 1.0
				elif mp.x >= vp_size.x - edge_pan_margin:
					pan.x += 1.0
				if mp.y <= edge_pan_margin:
					pan.y -= 1.0
				elif mp.y >= vp_size.y - edge_pan_margin:
					pan.y += 1.0

	if pan.length_squared() > 0.0:
		pan = pan.normalized()
		var scale_factor := lerpf(0.65, 2.2, zoom_t)
		var right := Vector3(cos(yaw_rad), 0.0, -sin(yaw_rad))
		var forward := Vector3(sin(yaw_rad), 0.0, cos(yaw_rad))
		position += (right * pan.x + forward * pan.y) * pan_speed * scale_factor * delta
		position.x = clampf(position.x, -world_bound, world_bound)
		position.z = clampf(position.z, -world_bound, world_bound)

	var yaw_delta := 0.0
	if Input.is_action_pressed("cam_yaw_left"):
		yaw_delta -= 1.0
	if Input.is_action_pressed("cam_yaw_right"):
		yaw_delta += 1.0
	# Steam Deck / Gamepad L2/R2 analog triggers smoothly zoom out/in.
	var lt := Input.get_joy_axis(0, JOY_AXIS_TRIGGER_LEFT)
	var rt := Input.get_joy_axis(0, JOY_AXIS_TRIGGER_RIGHT)
	if lt > 0.15 or rt > 0.15:
		_target_zoom_t = clampf(_target_zoom_t + (lt - rt) * delta * 0.85, 0.0, 1.0)
	var need_apply := false
	if yaw_delta != 0.0:
		yaw_rad = fposmod(yaw_rad + yaw_delta * yaw_speed * delta, TAU)
		need_apply = true
	if absf(zoom_t - _target_zoom_t) > 0.0002:
		zoom_t = lerpf(zoom_t, _target_zoom_t, 1.0 - exp(-12.0 * delta))
		if absf(zoom_t - _target_zoom_t) <= 0.0002:
			zoom_t = _target_zoom_t
		need_apply = true
	if need_apply:
		_apply_transform()


func _unhandled_input(event: InputEvent) -> void:
	if _is_input_blocked():
		_dragging_yaw = false
		return
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP and mb.pressed:
			_target_zoom_t = clampf(_target_zoom_t - 0.08, 0.0, 1.0)
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN and mb.pressed:
			_target_zoom_t = clampf(_target_zoom_t + 0.08, 0.0, 1.0)
		elif mb.button_index == MOUSE_BUTTON_MIDDLE:
			_dragging_yaw = mb.pressed
	elif event is InputEventMouseMotion and _dragging_yaw:
		var mm := event as InputEventMouseMotion
		yaw_rad = fposmod(yaw_rad - mm.relative.x * 0.008, TAU)
		_apply_transform()


func set_zoom_t(t: float) -> void:
	zoom_t = clampf(t, 0.0, 1.0)
	_target_zoom_t = zoom_t
	_apply_transform()


func get_pitch_deg() -> float:
	return lerpf(min_pitch_deg, max_pitch_deg, zoom_t)


func get_yaw_deg() -> float:
	return fposmod(rad_to_deg(yaw_rad), 360.0)


func set_yaw_rad(rad: float) -> void:
	yaw_rad = fposmod(rad, TAU)
	_apply_transform()


func unproject_world_pos(world_pos: Vector3) -> Vector2:
	if _camera == null:
		return Vector2(-99999.0, -99999.0)
	return _camera.unproject_position(world_pos)


func is_world_pos_behind_camera(world_pos: Vector3) -> bool:
	if _camera == null:
		return true
	return _camera.is_position_behind(world_pos)


func screen_to_plane_pos(screen_pos: Vector2, plane_y: float) -> Vector3:
	if _camera == null:
		return Vector3(position.x, plane_y, position.z)
	var origin := _camera.project_ray_origin(screen_pos)
	var dir := _camera.project_ray_normal(screen_pos)
	if absf(dir.y) < 0.0001:
		return Vector3(position.x, plane_y, position.z)
	var t := (plane_y - origin.y) / dir.y
	if t < 0.0:
		return Vector3(position.x, plane_y, position.z)
	var hit := origin + dir * t
	return Vector3(hit.x, plane_y, hit.z)


func screen_to_ground_pos(screen_pos: Vector2) -> Vector3:
	return screen_to_plane_pos(screen_pos, 0.0)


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
