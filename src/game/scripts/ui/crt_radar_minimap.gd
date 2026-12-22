extends Control

## Heavy riveted armored CRT Phosphor Radar Scope Minimap (docs/concepts/07-hud-mockup.jpg).
## Displays multi-ring phosphor gradient vignette, graduated sweep trail, bloom blips,
## camera viewport reticle, and click-to-pan navigation across the infinite frontier.

signal pan_requested(world_pos: Vector2)

var sweep_angle: float = 0.0
var radar_range: float = 96.0
var cam_world: Vector2 = Vector2.ZERO
var blips: PackedVector3Array = PackedVector3Array() # x, z, kind (0=city, 1=hostile, 2=fire)
var _dragging: bool = false

const CAB_DARK := Color(0.08, 0.095, 0.115, 0.98)
const CAB_PLATE := Color(0.15, 0.175, 0.21, 1.0)
const BEZEL_OUT := Color(0.24, 0.28, 0.33, 1.0)
const BEZEL_RIM := Color(0.54, 0.61, 0.68, 1.0)
const BEZEL_HI := Color(0.80, 0.86, 0.92, 1.0)
const BG_CRT_CORE := Color(0.045, 0.145, 0.175, 1.0)
const BG_CRT_EDGE := Color(0.015, 0.048, 0.062, 1.0)
const CYAN := Color(0.247, 0.820, 0.910, 1.0)
const AMBER := Color(0.949, 0.624, 0.239, 1.0)
const RED := Color(0.94, 0.24, 0.16, 1.0)


func _ready() -> void:
	custom_minimum_size = Vector2(180, 180)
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
	var rad := minf(size.x, size.y) * 0.5 - 14.0
	var rel := (local_pos - c) / maxf(rad, 1.0)
	if rel.length() > 1.0:
		rel = rel.normalized()
	pan_requested.emit(cam_world + rel * radar_range)


func _draw() -> void:
	var c := size * 0.5
	var rad := minf(size.x, size.y) * 0.5 - 13.0

	# Heavy beveled cast-iron cabinet with 45-degree chamfered corner plates & domed rivets
	var ch := 10.0
	var cab_poly := PackedVector2Array([
		Vector2(ch, 0), Vector2(size.x - ch, 0),
		Vector2(size.x, ch), Vector2(size.x, size.y - ch),
		Vector2(size.x - ch, size.y), Vector2(ch, size.y),
		Vector2(0, size.y - ch), Vector2(0, ch),
	])
	draw_colored_polygon(cab_poly, CAB_DARK)
	draw_polyline(PackedVector2Array([cab_poly[0], cab_poly[1], cab_poly[2], cab_poly[3], cab_poly[4], cab_poly[5], cab_poly[6], cab_poly[7], cab_poly[0]]), Color(0.02, 0.03, 0.04), 2.2)
	draw_rect(Rect2(5, 5, size.x - 10, size.y - 10), CAB_PLATE, false, 2.5)
	draw_line(Vector2(ch, 2), Vector2(size.x - ch, 2), BEZEL_RIM, 1.5)
	draw_line(Vector2(2, ch), Vector2(2, size.y - ch), BEZEL_RIM, 1.5)
	for rp in [Vector2(14, 14), Vector2(size.x - 14, 14), Vector2(14, size.y - 14), Vector2(size.x - 14, size.y - 14), Vector2(size.x * 0.5, 6), Vector2(size.x * 0.5, size.y - 6)]:
		draw_circle(rp + Vector2(0.8, 1.2), 3.4, Color(0, 0, 0, 0.7))
		draw_circle(rp, 3.2, BEZEL_RIM)
		draw_circle(rp + Vector2(-0.8, -0.8), 1.2, BEZEL_HI)

	# Heavy concentric armored CRT lens bezel + 36 fine compass graduation ticks
	draw_circle(c, rad + 7.5, Color(0.03, 0.04, 0.05, 1.0))
	draw_circle(c, rad + 5.2, BEZEL_OUT)
	draw_arc(c, rad + 4.2, deg_to_rad(195.0), deg_to_rad(325.0), 30, BEZEL_HI, 1.8)
	draw_circle(c, rad + 1.8, Color(0.02, 0.05, 0.06, 1.0))
	for ti in range(36):
		var ta := float(ti) * (TAU / 36.0)
		var t_in := rad - (6.0 if ti % 9 == 0 else (3.8 if ti % 3 == 0 else 2.2))
		draw_line(c + Vector2(cos(ta), sin(ta)) * t_in, c + Vector2(cos(ta), sin(ta)) * rad, Color(CYAN.r, CYAN.g, CYAN.b, 0.52 if ti % 3 == 0 else 0.25), 1.2 if ti % 9 == 0 else 0.8)

	# Multi-ring phosphor gradient CRT background vignette
	draw_circle(c, rad, BG_CRT_EDGE)
	for gi in range(6):
		var gf := 1.0 - float(gi) * 0.14
		var gcol := BG_CRT_EDGE.lerp(BG_CRT_CORE, float(gi) / 5.0)
		draw_circle(c, rad * gf, gcol)

	# Subtle radar phosphor grid lines & concentric range rings
	var grid_step := rad * 0.33
	for k in [-2, -1, 1, 2]:
		var off := float(k) * grid_step * 0.5
		if absf(off) < rad * 0.92:
			var span := sqrt(maxf(0.0, rad * rad - off * off))
			draw_line(c + Vector2(-span, off), c + Vector2(span, off), Color(CYAN.r, CYAN.g, CYAN.b, 0.10), 0.9)
			draw_line(c + Vector2(off, -span), c + Vector2(off, span), Color(CYAN.r, CYAN.g, CYAN.b, 0.10), 0.9)
	for f in [0.33, 0.66, 1.0]:
		draw_arc(c, rad * f, 0.0, TAU, 48, Color(CYAN.r, CYAN.g, CYAN.b, 0.28 if f < 1.0 else 0.65), 1.2)
	draw_line(c - Vector2(rad, 0), c + Vector2(rad, 0), Color(CYAN.r, CYAN.g, CYAN.b, 0.24), 1.0)
	draw_line(c - Vector2(0, rad), c + Vector2(0, rad), Color(CYAN.r, CYAN.g, CYAN.b, 0.24), 1.0)

	# Smooth 16-wedge alpha-graduated phosphor sweep trail + glowing lead line
	var wedges := 16
	var trail_rad := 0.85
	for wi in range(wedges):
		var f0 := float(wi) / float(wedges)
		var f1 := float(wi + 1) / float(wedges)
		var a0 := sweep_angle - trail_rad * (1.0 - f0)
		var a1 := sweep_angle - trail_rad * (1.0 - f1)
		var pts := PackedVector2Array([
			c,
			c + Vector2(cos(a0), sin(a0)) * rad,
			c + Vector2(cos(a1), sin(a1)) * rad,
		])
		draw_colored_polygon(pts, Color(0.28, 0.88, 0.96, 0.015 + f1 * f1 * 0.24))
	draw_line(c, c + Vector2(cos(sweep_angle), sin(sweep_angle)) * rad, Color(0.62, 0.98, 1.0, 0.95), 2.0)

	# Entity blips with soft phosphor bloom halos
	for b in blips:
		var rel := (Vector2(b.x, b.y) - cam_world) / radar_range
		if rel.length() > 0.93:
			continue
		var bp := c + rel * rad
		var kind := int(b.z)
		if kind == 0: # City structure / Boiler warm amber dot
			draw_circle(bp, 5.2, Color(AMBER.r, AMBER.g, AMBER.b, 0.28))
			draw_circle(bp, 2.7, AMBER)
		elif kind == 1: # Hostile radar contact pulsing red dot
			draw_circle(bp, 6.8, Color(RED.r, RED.g, RED.b, 0.34))
			draw_circle(bp, 3.0, RED)
		else: # Chemical fire
			draw_circle(bp, 6.2, Color(1.0, 0.44, 0.08, 0.38))
			draw_circle(bp, 3.2, Color(1.0, 0.56, 0.16, 0.98))

	# Subtle horizontal CRT phosphor scanlines clipped inside radar circle
	var scan_y := -rad + 2.0
	while scan_y < rad:
		var span_s := sqrt(maxf(0.0, rad * rad - scan_y * scan_y))
		draw_line(c + Vector2(-span_s, scan_y), c + Vector2(span_s, scan_y), Color(0.0, 0.03, 0.04, 0.14), 1.0)
		scan_y += 3.0

	# Camera center viewport reticle + curved CRT glass specular arc
	draw_rect(Rect2(c - Vector2(12, 8), Vector2(24, 16)), Color(0.88, 0.96, 1.0, 0.72), false, 1.2)
	draw_circle(c, 2.3, AMBER)
	draw_arc(c, rad - 4.0, deg_to_rad(202.0), deg_to_rad(282.0), 18, Color(0.90, 0.97, 1.0, 0.16), 3.4)
