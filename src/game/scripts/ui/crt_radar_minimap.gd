extends Control

## Interactive circular CRT Phosphor Radar Scope Minimap (docs/concepts/07-hud-mockup.jpg).
## Displays rotating cyan sweep arm, city/boiler heat blips, hostile radar contacts,
## camera viewport reticle, and click-to-pan navigation across the infinite frontier.

signal pan_requested(world_pos: Vector2)

var sweep_angle: float = 0.0
var radar_range: float = 96.0
var cam_world: Vector2 = Vector2.ZERO
var blips: PackedVector3Array = PackedVector3Array() # x, z, kind (0=city, 1=hostile, 2=fire)
var _dragging: bool = false

const BG_CRT := Color(0.035, 0.095, 0.115, 0.97)
const BEZEL_OUT := Color(0.18, 0.21, 0.25, 1.0)
const BEZEL_RIM := Color(0.46, 0.52, 0.58, 1.0)
const CYAN := Color(0.247, 0.820, 0.910, 1.0)
const AMBER := Color(0.949, 0.624, 0.239, 1.0)
const RED := Color(0.92, 0.24, 0.16, 1.0)


func _ready() -> void:
	custom_minimum_size = Vector2(158, 158)
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(delta: float) -> void:
	sweep_angle = fmod(sweep_angle + delta * 1.45, TAU)
	queue_redraw()


func update_radar(p_cam_world: Vector2, p_blips: PackedVector3Array) -> void:
	cam_world = p_cam_world
	blips = p_blips


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_dragging = event.pressed
		if event.pressed:
			_emit_pan(event.position)
	elif event is InputEventMouseMotion and _dragging:
		_emit_pan(event.position)


func _emit_pan(local_pos: Vector2) -> void:
	var c := size * 0.5
	var rad := minf(size.x, size.y) * 0.5 - 12.0
	var rel := (local_pos - c) / maxf(rad, 1.0)
	if rel.length() > 1.0:
		rel = rel.normalized()
	pan_requested.emit(cam_world + rel * radar_range)


func _draw() -> void:
	var c := size * 0.5
	var rad := minf(size.x, size.y) * 0.5 - 10.0

	# Square riveted steel housing backing + circular recessed CRT scope
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.09, 0.11, 0.13, 0.96))
	draw_rect(Rect2(2, 2, size.x - 4, size.y - 4), BEZEL_RIM, false, 2.0)
	for rp in [Vector2(8, 8), Vector2(size.x - 8, 8), Vector2(8, size.y - 8), Vector2(size.x - 8, size.y - 8)]:
		draw_circle(rp, 2.8, BEZEL_RIM)

	draw_circle(c, rad + 4.0, BEZEL_OUT)
	draw_circle(c, rad + 1.5, BEZEL_RIM)
	draw_circle(c, rad, BG_CRT)

	# Concentric phosphor range rings & crosshairs
	for f in [0.33, 0.66, 1.0]:
		draw_arc(c, rad * f, 0.0, TAU, 40, Color(0.247, 0.820, 0.910, 0.24 if f < 1.0 else 0.55), 1.2)
	draw_line(c - Vector2(rad, 0), c + Vector2(rad, 0), Color(0.247, 0.820, 0.910, 0.20), 1.0)
	draw_line(c - Vector2(0, rad), c + Vector2(0, rad), Color(0.247, 0.820, 0.910, 0.20), 1.0)

	# Rotating cyan radar sweep wedge + bright lead ray
	var pts := PackedVector2Array()
	pts.append(c)
	for i in range(9):
		var a := sweep_angle - 0.58 + (float(i) / 8.0) * 0.58
		pts.append(c + Vector2(cos(a), sin(a)) * rad)
	draw_colored_polygon(pts, Color(0.247, 0.820, 0.910, 0.20))
	draw_line(c, c + Vector2(cos(sweep_angle), sin(sweep_angle)) * rad, Color(0.45, 0.94, 1.0, 0.88), 1.8)

	# Entity blips (world positions relative to camera center!)
	for b in blips:
		var rel := (Vector2(b.x, b.y) - cam_world) / radar_range
		if rel.length() > 0.94:
			continue
		var bp := c + rel * rad
		var kind := int(b.z)
		if kind == 0: # City structure / Boiler warm amber dot
			draw_circle(bp, 2.8, AMBER)
		elif kind == 1: # Hostile radar contact pulsing red dot
			draw_circle(bp, 4.2, Color(RED.r, RED.g, RED.b, 0.40))
			draw_circle(bp, 2.6, RED)
		else: # Chemical fire
			draw_circle(bp, 3.4, Color(1.0, 0.44, 0.08, 0.95))

	# Camera center viewport reticle
	draw_rect(Rect2(c - Vector2(10, 7), Vector2(20, 14)), Color(0.85, 0.95, 1.0, 0.65), false, 1.0)
	draw_circle(c, 2.2, AMBER)
