<div align="center">

# ⚡ MacroFlow

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

**Modern, open-source, visual node-based macro builder and automation engine for Windows.**  
Build complex automation workflows, computer vision bots, and game macros by connecting visual nodes with Bezier curves — no coding required.

---

![MacroFlow Preview](assets/preview.png)

</div>

## ✨ Key Features

- **Visual Node-Based Editor & Liquid Glass UI:** Frameless dark dot-grid canvas with a transparent header bar, glassmorphic panels, crisp vector scaling at any zoom level, custom contour cursor, and rich hover tooltips.
- **Interactive Screen Point Map (`Pick` Mode):** View all configured click/color coordinates across your macro as live pulsing markers directly over your screen, hover to inspect nodes, or right-click to remove points instantly.
- **30+ Built-in Action Nodes across 6 Categories:**
  - **Triggers:** Hotkey Trigger (Press / Hold / Toggle), Pixel Trigger, Image Trigger, Timer/Schedule, Window Trigger, Process Start/Exit, AFK Idle Trigger.
  - **Mouse:** Mouse Click (with anti-detect random coordinate jitter `±px`), Mouse Move (Bezier human-like curve), Relative Move (`dX, dY`), Drag & Drop, Scroll, Spiral Search, Click Color in Area.
  - **Keyboard:** Key Press, Key Hold/Release, Key Spam (Rapid Fire CPS), Type Text (humanized delay), Key Combos, Wait For Key, Clipboard Read/Write.
  - **Logic & Flow:** Randomized Delay, Loop (Fixed / Infinite), While Pixel/Image, Counters & Variables, If/Else Conditions, Random Branch (`%`), Switch, Cooldown/Rate Limiter, Sub-Macros.
  - **Vision & OCR:** Template Image Search (OpenCV), Pixel Color Check (with tolerance), Wait For Image/Pixel, Count Matches, Screenshot Region, and optional OCR text recognition.
  - **System:** Window Focus, Launch App/Script, Close Process, Volume/Media Control, Play Sound, Notifications, HTTP/Discord/Telegram Webhooks.
- **Instant Bilingual Support:** Seamless switching between **English** and **Russian** (`EN / RU`) in Settings.

---

## 🔁 RGB Loop Rings, Chains & Batch Editing

- **Animated RGB Loop Rings:** Drag a wire from the end of a chain back to an earlier node (or `Trigger`) to turn the entire ring into a flowing neon RGB loop (`↻ ∞` or `↻ Nx`) whose animation speed dynamically reflects your `Loop Delay`. Right-click any ring segment to edit mode, delay, or delete the loop.
- **Multi-Select & Batch Edit:** Drag with **Right Mouse Button** on empty canvas (or `Shift + click` / `Shift + drag`) to select multiple nodes. Right-click a selection to batch-edit parameters across matching node types (`◀ Mouse Click (3) ▶`).
- **Quick Chaining:** Floating **`Chain`** and **`Chain & Loop`** pill appears above 2+ selected nodes to wire them in one click.
- **Shortcuts:** `Ctrl + A` (Select All), `Ctrl + D` (Clone with connections), `Ctrl + Z` / `Ctrl + Y` (Undo / Redo), `Delete` / `Backspace` (Remove).

---

## 🧩 Templates

`+ New Macro` offers 14 built-in starting templates. If a template's trigger key is already taken, the next free one is automatically assigned and shown on the card.

| Template | Flow | Preferred key |
| :--- | :--- | :--- |
| **Empty Canvas** | Blank sheet | None |
| **Smart Auto-Clicker** | Click `±5 px` → `80–150 ms` delay, looped | `F6` |
| **Vision Image Bot** | Image search → click or wait, looped | `F7` |
| **Conditional Loop** | Pixel color → key press → counter → delay, looped | `F8` |
| **Rapid Fire / Key Spam** | High-speed key spam with randomized cooldown, looped | Auto |
| **Humanized Bezier Clicker** | Curved Bezier mouse movement + jitter click, looped | Auto |
| **Auto-Loot & Spiral Search** | Spiral color/target search + click, looped | Auto |
| **OCR Text Watcher** | Screen region OCR check → conditional click & sound | Auto |
| **Anti-AFK Movement** | Randomized WASD movement branches with long delays | Auto |
| **Pixel Health / Mana Pot** | Pixel color trigger → potion hotkey + cooldown | Auto |
| **Screen Monitor + Webhook** | Wait for image → screenshot + Discord/Telegram webhook | Auto |
| **Window Auto-Focus** | Auto-focus target window → click & humanized typing | Auto |
| **Multi-Point Farm Route** | 3-point sequential farm route in a closed RGB loop | Auto |
| **Drag & Drop Sorter** | Automated inventory slot drag & drop counter loop | Auto |

*Note: Template coordinates are placeholders — set your own with `Pick` (and `Capture` the target image) before running. Templates are stored in `macros/templates/`.*

---

## ⏺ Action Recorder

Press **Record** (or `F9`) to minimize the window into a floating `REC` HUD counter, perform your mouse/keyboard actions in real time, and press `F9` again to save and auto-generate a connected node graph (`Save Recorded Macro`).

## 🎯 Target Window

Pick a target window in the top bar (default: `All Screen (Global)`). Point coordinates and search areas automatically follow that window's client area, and execution pauses safely while another window is active (`Alt+Tab`).

## 🖱️ Drag and Drop & Execution Highlight

- **Dock Spawn & Drag:** Click a node in the bottom dock to spawn it at the center, or drag it onto the canvas with a live ghost preview (`Esc` cancels).
- **Live Execution Glow:** The active node glows in real time while the macro runs (toggleable in `Settings → General → Highlight Execution`).

---

## 🚀 Quick Start (Windows `.exe`)

1. Go to the [**Releases**](../../releases/latest) page.
2. Download **`MacroFlow.exe`**.
3. Run `MacroFlow.exe` — no Python installation or external dependencies required.

## 🛠️ Run from Source

``bash
pip install -r requirements.txt
# Optional: enable OCR vision support
pip install -r requirements-ocr.txt

python main.py
``

On Windows you can also double-click `run.bat` (or `build.bat` to compile `dist/MacroFlow.exe`).

---

## 📄 License

Distributed under the **MIT License**. See `LICENSE` for more information.