# ⚡ MacroFlow

![Python](https://shields.io)
![PySide6](https://shields.io)
![Platform](https://shields.io)
![License](https://shields.io)

**MacroFlow** is a modern, open-source, visual node-based macro builder and automation engine for Windows. Build complex automation workflows by connecting visual nodes with Bezier curves — no coding required.

---

![MacroFlow Preview](assets/preview.png)

![MacroFlow Preview](assets/preview.png)

## ✨ Key Features

- **Visual Node-Based Editor:** Connect triggers, actions, conditions, and loops using smooth Bezier curves with 4-way pins (Top, Bottom, Left, Right).
- **Interactive Screen Point Map (`Pick` Mode):** View all configured click/color coordinates across your macro as live pulsing markers directly over your screen, hover to inspect nodes, or right-click to remove points instantly.
- **30+ Built-in Action Nodes across 6 Categories:**
  - **Triggers:** Hotkey Trigger (Press / Hold / Toggle), Pixel Trigger, Image Trigger, Timer/Schedule, Window Trigger, Process Start/Exit, AFK Idle Trigger.
  - **Mouse:** Mouse Click (with anti-detect random coordinate jitter `±px`), Mouse Move (Bezier human-like curve), Relative Move (`dX, dY`), Drag & Drop, Scroll, Spiral Search, Click Color in Area.
  - **Keyboard:** Key Press, Key Hold/Release, Key Spam (Rapid Fire CPS), Type Text (humanized delay), Key Combos, Wait For Key, Clipboard Read/Write.
  - **Logic & Flow:** Randomized Delay, Loop (Fixed / Infinite), While Pixel/Image, Counters & Variables, If/Else Conditions, Random Branch (`%`), Switch, Cooldown/Rate Limiter, Sub-Macros.
  - **Vision (Computer Vision):** Template Image Search (OpenCV), Pixel Color Check (with tolerance), Wait For Image/Pixel, Count Matches, Screenshot Region.
  - **System:** Window Focus, Launch App/Script, Close Process, Volume/Media Control, Play Sound, Notifications, HTTP/Discord/Telegram Webhooks.
- **Frameless Modern Dark UI:** Custom vector SVG icons, modal overlays with backdrop blur, custom contour cursor, and rich hover tooltips.
- **Instant Bilingual Support:** Seamless switching between **English** and **Russian** (`EN / RU`) in Settings.

## 🔁 Loop Threads & Chains

- **Loop Thread:** drag a wire from the end of a chain back to an earlier node (or to another pin of the same node). Click or right-click it to set the mode (Infinite / Count / Until Stop) and Loop Delay, or to delete it.
- **Multi-select:** `Shift + click` nodes or `Shift + drag` a box, then drag the group.
- **Chain / Chain & Loop:** appear above 2+ selected nodes.

---

## 🚀 Quick Start (Windows `.exe`)

1. Go to the [**Releases**](../../releases/latest) page.
2. Download **`MacroFlow.exe`**.
3. Run `MacroFlow.exe` — no Python installation or external dependencies required.

---

## 🛠️ Run from Source

```bash
pip install -r requirements.txt
python main.py
```

On Windows you can also double-click `run.bat`.

---

## 📄 License

Distributed under the **MIT License**. See `LICENSE` for more information.


