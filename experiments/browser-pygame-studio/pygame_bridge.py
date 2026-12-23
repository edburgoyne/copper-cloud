"""Experimental worker-only adapter for a subset of pygame-ce.

pygame's drawing, surfaces, fonts and events are real pygame-ce objects. The
window, input and clock are adapted because SDL's browser window needs a DOM.
This is compatibility glue, not a Python or JavaScript security sandbox.
"""
import asyncio
import json
import sys
import time
import types

import pygame
from js import studio_capture_mouse, studio_present, studio_should_render, studio_take_input

_screen = None
_events = []
_held = set()
_mouse_position = (0, 0)
_mouse_buttons = set()
_last_mouse_position = (0, 0)
_mouse_travel = [0, 0]
_grabbed = False
_key_repeat = (0, 0)
_opengl = None
_real_sleep = asyncio.sleep
_frame_deadline = None


async def _browser_sleep(delay, result=None):
    # Account for work done during the frame instead of adding 1/60s after it.
    global _frame_deadline
    if delay == 0:
        now = time.perf_counter()
        if _frame_deadline is None or now - _frame_deadline > 0.1:
            _frame_deadline = now + 1 / 60
        wait = max(0, _frame_deadline - now)
        _frame_deadline += 1 / 60
        return await _real_sleep(wait, result)
    return await _real_sleep(delay, result)


def _init():
    pygame.font.init()
    return (1, 0)


def _set_mode(size=(640, 480), flags=0, depth=0, display=0, vsync=0):
    global _screen, _opengl
    width, height = map(int, size)
    if not width and not height:
        width, height = 1280, 720
    if not (1 <= width <= 1280 and 1 <= height <= 960):
        raise ValueError("Studio preview size must be between 1x1 and 1280x960")
    if flags & pygame.OPENGL:
        _opengl = sys.modules["_studio_gl"]
        _opengl.create(width, height)
    else:
        _opengl = None
    _screen = pygame.Surface((width, height))
    return _screen


def _flip(*_args):
    if _screen is None:
        raise pygame.error("No studio display has been created")
    if not studio_should_render():
        return
    if _opengl is not None:
        _opengl.present()
        return
    width, height = _screen.get_size()
    studio_present(width, height, pygame.image.tobytes(_screen, "RGBA"))


def studio_install_opengl(source):
    """Load the OpenGL modules. The worker calls this only for 3D programs."""
    module = types.ModuleType("_studio_gl")
    sys.modules["_studio_gl"] = module
    exec(compile(source, "studio_gl.py", "exec"), module.__dict__)
    module.install()


def _key_code(code):
    special = {
        "ArrowUp": pygame.K_UP, "ArrowDown": pygame.K_DOWN,
        "ArrowLeft": pygame.K_LEFT, "ArrowRight": pygame.K_RIGHT,
        "Space": pygame.K_SPACE, "Escape": pygame.K_ESCAPE,
        "Enter": pygame.K_RETURN, "Backspace": pygame.K_BACKSPACE,
        "ShiftLeft": pygame.K_LSHIFT, "ShiftRight": pygame.K_RSHIFT,
        "Delete": pygame.K_DELETE, "Home": pygame.K_HOME, "End": pygame.K_END,
        "PageUp": pygame.K_PAGEUP, "PageDown": pygame.K_PAGEDOWN,
        "Minus": pygame.K_MINUS, "Equal": pygame.K_EQUALS, "Comma": pygame.K_COMMA,
        "Period": pygame.K_PERIOD, "Slash": pygame.K_SLASH, "Semicolon": pygame.K_SEMICOLON,
        "Quote": pygame.K_QUOTE, "BracketLeft": pygame.K_LEFTBRACKET, "BracketRight": pygame.K_RIGHTBRACKET,
        "Backslash": pygame.K_BACKSLASH, "Backquote": pygame.K_BACKQUOTE,
        "Tab": pygame.K_TAB, "CapsLock": pygame.K_CAPSLOCK, "Insert": pygame.K_INSERT,
        "NumpadAdd": pygame.K_KP_PLUS, "NumpadSubtract": pygame.K_KP_MINUS,
        "NumpadMultiply": pygame.K_KP_MULTIPLY, "NumpadDivide": pygame.K_KP_DIVIDE,
        "NumpadDecimal": pygame.K_KP_PERIOD, "NumpadEnter": pygame.K_KP_ENTER,
    }
    if code in special:
        return special[code]
    if len(code) == 4 and code.startswith("Key") and code[3].isalpha():
        return ord(code[3].lower())
    if len(code) == 6 and code.startswith("Digit") and code[5].isdigit():
        return ord(code[5])
    if code.startswith("Numpad") and code[6:] in tuple("0123456789"):
        return getattr(pygame, f"K_KP{code[6:]}")
    if code.startswith("F") and code[1:] in tuple(str(number) for number in range(1, 13)):
        return getattr(pygame, f"K_{code}")
    return pygame.K_UNKNOWN


def _pump():
    global _mouse_position, _last_mouse_position
    for item in json.loads(studio_take_input()):
        kind = item.get("type")
        if kind == "blur":
            for key in tuple(_held):
                _events.append(pygame.event.Event(pygame.KEYUP, key=key, unicode="", mod=0))
            for button in tuple(_mouse_buttons):
                _events.append(
                    pygame.event.Event(
                        pygame.MOUSEBUTTONUP, pos=_mouse_position, button=button
                    )
                )
            _held.clear()
            _mouse_buttons.clear()
        elif kind == "keydown" and item.get("repeat") and not _key_repeat[0]:
            continue  # Like Pygame, a held key repeats only after key.set_repeat().
        elif kind in ("keydown", "keyup"):
            key = _key_code(str(item.get("code", "")))
            if kind == "keydown":
                _held.add(key)
            else:
                _held.discard(key)
            event_type = pygame.KEYDOWN if kind == "keydown" else pygame.KEYUP
            _events.append(pygame.event.Event(event_type, key=key, unicode=str(item.get("key", "")), mod=0))
        elif kind in ("mousemove", "mousedown", "mouseup"):
            _last_mouse_position = _mouse_position
            captured = kind == "mousemove" and "dx" in item
            if not captured:
                _mouse_position = (int(item.get("x", 0)), int(item.get("y", 0)))
            button = int(item.get("button", 1))
            if kind == "mousedown":
                _mouse_buttons.add(button)
            elif kind == "mouseup":
                _mouse_buttons.discard(button)
            if kind == "mousemove":
                # A captured mouse reports movement only, so it never stops at an edge.
                rel = (int(item["dx"]), int(item["dy"])) if captured else (
                    _mouse_position[0] - _last_mouse_position[0], _mouse_position[1] - _last_mouse_position[1])
                _mouse_travel[0] += rel[0]
                _mouse_travel[1] += rel[1]
                _events.append(pygame.event.Event(pygame.MOUSEMOTION, pos=_mouse_position, rel=rel, buttons=_get_mouse_buttons()))
            else:
                event_type = pygame.MOUSEBUTTONDOWN if kind == "mousedown" else pygame.MOUSEBUTTONUP
                _events.append(pygame.event.Event(event_type, pos=_mouse_position, button=button))
    if len(_events) > 256:
        del _events[:-256]


def _get_events(eventtype=None, pump=True, exclude=None):
    _pump()
    if eventtype is None and exclude is None:
        result = _events[:]
        _events.clear()
        return result
    allowed = None if eventtype is None else {eventtype} if isinstance(eventtype, int) else set(eventtype)
    excluded = set() if exclude is None else {exclude} if isinstance(exclude, int) else set(exclude)
    selected = [event for event in _events if (allowed is None or event.type in allowed) and event.type not in excluded]
    _events[:] = [event for event in _events if event not in selected]
    return selected


class _Pressed:
    def __getitem__(self, key):
        return key in _held


def _pressed():
    _pump()
    return _Pressed()


def _get_mouse_buttons(num_buttons=3):
    return tuple(number in _mouse_buttons for number in range(1, num_buttons + 1))


def _mouse_pos():
    _pump()
    return _mouse_position


def _mouse_pressed(num_buttons=3):
    _pump()
    return _get_mouse_buttons(num_buttons)


def _mouse_rel():
    _pump()
    travel = tuple(_mouse_travel)
    _mouse_travel[:] = [0, 0]
    return travel


def _set_grab(on):
    global _grabbed
    if _grabbed != bool(on):
        _grabbed = bool(on)
        studio_capture_mouse(_grabbed)


def _set_repeat(delay=0, interval=0):
    global _key_repeat
    _key_repeat = (int(delay), int(interval or delay))


class _Clock:
    def __init__(self):
        self._last = time.perf_counter()
        self._elapsed = 0

    def tick(self, _fps=0):
        now = time.perf_counter()
        self._elapsed = max(0, round((now - self._last) * 1000))
        self._last = now
        return self._elapsed

    tick_busy_loop = tick

    def get_time(self):
        return self._elapsed

    get_rawtime = get_time

    def get_fps(self):
        return 1000 / self._elapsed if self._elapsed else 0.0


pygame.init = _init
pygame.quit = lambda: None
pygame.display.set_mode = _set_mode
pygame.display.get_surface = lambda: _screen
pygame.display.flip = _flip
pygame.display.update = _flip
pygame.display.set_caption = lambda *_args: None
pygame.event.get = _get_events
pygame.event.pump = _pump
pygame.key.get_pressed = _pressed
pygame.key.get_mods = lambda: 0
pygame.key.set_repeat = _set_repeat
pygame.key.get_repeat = lambda: _key_repeat
pygame.mouse.get_pos = _mouse_pos
pygame.mouse.get_pressed = _mouse_pressed
pygame.mouse.get_rel = _mouse_rel
# The page hides and captures the cursor for set_grab(True), so these do nothing.
pygame.mouse.set_visible = lambda *_args: True
pygame.mouse.set_pos = lambda *_args: None
pygame.event.set_grab = _set_grab
pygame.event.get_grab = lambda: _grabbed
pygame.display.gl_set_attribute = lambda *_args: None
pygame.time.Clock = _Clock


async def studio_execute(source):
    """Execute the submitted file and wait for its Pygbag-style asyncio.run()."""
    global _frame_deadline
    _frame_deadline = None
    tasks = []
    original_run, original_sleep = asyncio.run, asyncio.sleep

    def schedule(coro, **_kwargs):
        task = asyncio.create_task(coro)
        tasks.append(task)
        return task

    try:
        # Pyodide already has an event loop. Schedule Pygbag-style entry points.
        asyncio.run = schedule
        asyncio.sleep = _browser_sleep
        namespace = {"__name__": "__main__", "__file__": "main.py"}
        exec(compile(source, "main.py", "exec"), namespace)
        if tasks:
            await asyncio.gather(*tasks)
    finally:
        asyncio.run, asyncio.sleep = original_run, original_sleep
