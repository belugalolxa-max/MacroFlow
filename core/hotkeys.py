"""Безопасная работа с биндами: пустое значение значит «не задано»."""
import ctypes
import keyboard

MOUSE = {"mouse4": (0x05, 1), "mouse5": (0x06, 2)}  # имя: (VK, номер боковой кнопки)

def clean(value):
    text = str(value or "").strip().lower()
    return "" if text == "none" else text

def parts(value):
    return [p.strip() for p in clean(value).split("+") if p.strip()]

def has_mouse(value):
    return any(p in MOUSE for p in parts(value))

def is_pressed(value):
    keys = parts(value)
    try:
        return bool(keys) and all(
            ctypes.windll.user32.GetAsyncKeyState(MOUSE[k][0]) & 0x8000 if k in MOUSE else keyboard.is_pressed(k)
            for k in keys)
    except (ValueError, KeyError):
        return False
