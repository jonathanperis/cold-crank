class_name UiFonts
extends RefCounted

## Shared cached typography helper ensuring Barlow Condensed falls back cleanly
## to DejaVu Sans / DejaVu Sans Bold for symbols (▶, ✓, ○, ▲, ▼), accents, and Cyrillic.

static var _semi_cached: Font = null
static var _bold_cached: Font = null


static func semi() -> Font:
	if _semi_cached != null:
		return _semi_cached
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-SemiBold.ttf"):
		var base := load("res://assets/fonts/BarlowCondensed-SemiBold.ttf") as Font
		if base is FontFile and ResourceLoader.exists("res://assets/fonts/DejaVuSans.ttf"):
			var fb := load("res://assets/fonts/DejaVuSans.ttf") as Font
			if fb != null and not (base as FontFile).fallbacks.has(fb):
				(base as FontFile).fallbacks = [fb]
		_semi_cached = base
	return _semi_cached


static func bold() -> Font:
	if _bold_cached != null:
		return _bold_cached
	if ResourceLoader.exists("res://assets/fonts/BarlowCondensed-Bold.ttf"):
		var base := load("res://assets/fonts/BarlowCondensed-Bold.ttf") as Font
		if base is FontFile and ResourceLoader.exists("res://assets/fonts/DejaVuSans-Bold.ttf"):
			var fb := load("res://assets/fonts/DejaVuSans-Bold.ttf") as Font
			if fb != null and not (base as FontFile).fallbacks.has(fb):
				(base as FontFile).fallbacks = [fb]
		_bold_cached = base
	return _bold_cached


static func clear_cache() -> void:
	_semi_cached = null
	_bold_cached = null
