# State Machine Callbacks — Reactive Wall / Hundred Heads Festival 2026
# Outputs: state (0=ambient / 1=interactive), crossfade (0.0–1.0), person_present (0/1)

from typing import Any

# Hysteresis thresholds
ENTER_THRESHOLD = 0.5   # seconds of presence before switching to interactive
LEAVE_THRESHOLD = 3.0   # seconds of absence before returning to ambient
FADE_SPEED      = 0.5   # crossfade units per second  (0.5 = 2-second full transition)

# ── Module-level persistent state (survives cook cycles, resets on DAT reload) ──
_prev_time      = None
_presence_timer = 0.0
_absence_timer  = 0.0
_state          = 0      # 0 = ambient, 1 = interactive
_crossfade      = 0.0


def onSetupParameters(scriptOp: scriptCHOP):
	return


def onPulse(par: Any):
	return


def onCook(scriptOp: scriptCHOP):
	global _prev_time, _presence_timer, _absence_timer, _state, _crossfade

	scriptOp.clear()
	scriptOp.numSamples = 1

	# ── Delta time ───────────────────────────────────────────────────────────
	now = absTime.seconds
	if _prev_time is None:
		_prev_time = now
	dt = now - _prev_time
	if dt <= 0:
		dt = 1.0 / 60.0
	_prev_time = now

	# ── Read landmark presence from null9 (chan1 = landmark count) ───────────
	try:
		landmark_val = op('/project1/null9')['chan1']
		person_raw = 1 if landmark_val > 0.01 else 0
	except Exception:
		person_raw = 0

	# ── Hysteresis timers ────────────────────────────────────────────────────
	if person_raw:
		_presence_timer += dt
		_absence_timer   = 0.0
		if _presence_timer >= ENTER_THRESHOLD:
			_state = 1
	else:
		_absence_timer  += dt
		_presence_timer  = 0.0
		if _absence_timer >= LEAVE_THRESHOLD:
			_state = 0

	# ── Smooth crossfade ─────────────────────────────────────────────────────
	target = float(_state)
	if _crossfade < target:
		_crossfade = min(_crossfade + FADE_SPEED * dt, 1.0)
	else:
		_crossfade = max(_crossfade - FADE_SPEED * dt, 0.0)

	# ── Write output channels ────────────────────────────────────────────────
	scriptOp.appendChan('state')[0]          = float(_state)
	scriptOp.appendChan('crossfade')[0]      = _crossfade
	scriptOp.appendChan('person_present')[0] = float(person_raw)
