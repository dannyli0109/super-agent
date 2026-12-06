# CardCam Zero

A 3D-printable camera shell and a Fujifilm-inspired camera app for the
[M5Stack Cardputer Zero](https://docs.m5stack.com/en/CardputerZero), sized for
the **Bambu Lab X2D** (256 × 256 × 260 mm).

![CardCam Zero, rear view with the mechanical key panel and the live camera app](case/renders/back_ui.png)

**Mechanical controls only.** Nine printed plungers press the Cardputer Zero's
own keyboard keys (space, W/A/D + Alt, O, K, P, L). There is **no MCP23017, no PCB,
no wiring and no firmware change** — the app maps those keys.

## 中文简介

CardCam Zero 把 M5Stack Cardputer Zero（IMX219 摄像头）变成一台可 3D 打印的相机：
外壳正面是镜头和手柄，背面是屏幕、键盘和**机械按键面板**，顶部边缘保持开放
（EXT 排针/microSD 可访问）。九颗打印按键通过顶杆直接压 Cardputer Zero 自带键盘
的按键——**不需要 MCP23017、电路板、焊接或额外电子元件**。

- 快门 = 空格键；方向键 = W/A/D + Alt（十字，S 为中心）；变焦 −/+ = O/K；预览 = P；删除 = L
- 9 个打印 STL：前壳、后盖、按键面板、按键、快门帽、镜头筒、镜头圈、遮光罩、试配规
- Bambu Lab X2D 打印；PETG/PLA；4 × M2.5 + 2 × M2 螺丝、1/4-20 三脚架螺母
- 带 8 种富士风格原始滤镜的 CardCam 应用；80 项测试、可复现截图和 headless demo

## What is in this repository

| Path | Contents |
|---|---|
| `case/` | Parametric OpenSCAD, 9 print-ready STLs, fit gauge, renders |
| `app/` | CardCam Zero camera app (Python 3.11 target), tests, screenshots |
| `hardware/` | Mechanical key-panel layout (`keymap.png`) and its generator |
| `docs/` | Design notes, BOM, print settings, assembly, key-panel build |
| `.github/` | CI: app tests/demo, STL validation, OpenSCAD smoke test |

## How it works

The Cardputer Zero is 84 × 54 × 23.1 mm. Its **back** carries the IMX219
camera (lens at x = 0, 6.2 mm below the top edge); its **front** has the
320 × 170 screen and the 46-key keyboard. The case therefore puts the lens on
the camera **front**, leaves the screen/keyboard exposed on the **back**, and
adds:

- a **mechanical key panel** over the lower keyboard: nine captive caps whose
  stems press the built-in keys. The shutter is the **space** key (big red
  cap); the D-pad is **W/A/D + Alt** (S is the cross centre); zoom −/+ are **O/K**; preview is **P**;
  delete is **L**. The app already maps these keys, so no firmware or drivers
  are involved.
- a right-hand grip, a 1/4-20 tripod boss, a friction-fit screen hood, and a
  first-print **fit gauge** (device thickness and corner radii).
- the screen and number row above the panel stay visible; the top edge
  (EXT header, microSD) stays open. The panel unscrews (2 × M2) for full
  keyboard use.

![Front: lens ring, right grip, tripod base](case/renders/front.png)

![Rear controls: mechanical caps, shutter in red](case/renders/controls.png)

## Quick start — case

> The design is **not physically printed or fitted yet**. Print the fit gauge
> first; it takes a few minutes and catches any device/keyboard tolerance
> issues before the large parts.

1. **Print the gauge**: `case/stl/print/09_fit_gauge.stl` in the same profile
   you will use for the case. Slide the Cardputer into it; the 23.7 mm
   thickness clearance and 4.2 mm corner radius must be comfortable, not tight.
2. Print `01_front_body.stl` … `08_screen_hood.stl` (see
   [docs/print.md](docs/print.md) for orientation, supports, colours and
   material estimates).
3. Follow [docs/assembly.md](docs/assembly.md). In short: glue the lens ring
   into the lens housing and the housing onto the front body; place the device;
   close the rear bezel (4 × M2.5 × 8); insert the nine caps into the key panel
   from the inside; trim each stem so it just touches its key at rest; screw
   the panel to the rear bezel (2 × M2 × 5); fit the red shutter cap; fit the
   hood.
4. Install the app on the device and test each mechanical key. The app is
   keyboard-only; the panel simply presses keys.

## Quick start — app

```bash
cd app
python3 -m pip install -r requirements.txt
python3 -m pytest -q                      # 80 tests, no hardware needed
python3 -m cardcam --demo --out /tmp/cardcam-demo   # deterministic screenshots
python3 run.py                            # mock camera + window on a desktop
python3 run.py --camera picamera2         # on the Cardputer Zero
```

The app has a live 4:3 viewfinder, 1640 × 1232 JPEG + EXIF capture, 1–3×
digital zoom, ±2 EV, review/delete-to-trash, a film picker and **eight
original Fujifilm-inspired looks** (Provia, Velvia, Astia, Classic Chrome,
Classic Negative, Acros, Eterna, Nostalgic Neg) rendered through 33³ sRGB
LUTs. See [app/README.md](app/README.md) for the controls, the mock camera,
the film maths and the device notes.

### Mechanical controls → app keys

| Physical control | Built-in key | App action |
|---|---|---|
| Shutter (red cap) | `space` | take photo / confirm |
| D-pad | `W` / `A` / `D` + `Alt` | up/left/right/down (cross; S is the centre; EV, film, review) |
| Zoom − / + | `O` / `K` | 1×–3× digital zoom |
| Preview | `P` | review the last shot |
| Delete | `L` | move the current shot to the trash |

The D-pad's left/right changes film in live view; up/down changes EV; in
review it navigates shots. The keyboard works normally with the panel off
(6/5/7/8/DEL and the arrow keys are also mapped).

![Mechanical key map](hardware/keymap.png)

## BOM

| Item | Qty | Notes |
|---|---|---|
| Cardputer Zero (C154) | 1 | with IMX219 camera |
| Bambu Lab X2D | 1 | 256 × 256 × 260 mm |
| PETG or PLA | ~65 g | black body/panel; ~2 g red shutter; ~2 g silver ring |
| M2.5 × 8 mm screw | 4 | rear bezel |
| M2 × 5 mm self-tapping screw | 2 | key panel |
| 1/4-20 heat-set insert, 6.4 × 8 mm | 1 | tripod |
| 1–2 mm foam pad | 2 | device cushion, optional |
| Glue (CA or epoxy) | — | lens ring, lens housing |
| Tools | — | 2 mm and 1.5 mm hex keys, craft knife (stem trim), calipers |

There are **no electronic components** in this build. No soldering iron, no
MCP23017, no perfboard, no header, no wires. See [docs/bom.md](docs/bom.md)
for sources and notes.

## Print settings (starting point)

- Bambu Lab X2D, 0.4 mm nozzle, 0.2 mm layer, 3 walls, 4 top/bottom,
  15 % gyroid, no ironing.
- Black PETG for the body/panel/caps; red for the shutter cap; silver/grey
  for the lens ring. A 5 mm brim helps the tall front body and the small caps.
- The front body prints standing on its base; the rear bezel/key panel flat;
  the caps head-up; the shutter cap socket-down; the lens housing/ring and
  hood as oriented by their wrappers. All STLs have their lowest point at
  z = 0 and fit the bed.
- Print the fit gauge first. See [docs/print.md](docs/print.md) for the full
  plate/support plan.

## Verification and status

- **App**: 80 tests pass (`pytest -q`); the headless demo produces the nine
  committed screenshots byte-for-byte; the film LUTs are deterministic.
- **Case**: all 9 STLs are watertight, have positive volume, their lowest
  point is z = 0 and they fit the X2D bed (`python3 case/validate.py`).
- **CI**: app tests + demo, committed-STL validation and an OpenSCAD source
  smoke test on every push/PR.
- **Not verified physically**: no print, dry fit or hardware run here. The
  key positions come from M5Stack's public front-cover structure; the stems
  are intentionally long and must be trimmed to the real keys. The camera
  aperture sits 6.2 mm below the top edge on the centre line; if your unit
  differs, `LENS_Z` / `LENS_X` are the parameters to adjust.
- **Baseline**: this is a new project (the repository started empty), so the
  "before" in the PR is a bare-device reference render and the previous
  electronics panel revision, not a prior consumer implementation.
- The film looks are **original approximations**, not official Fujifilm LUTs
  or profiles.

## Repository conventions

- The committed STLs in `case/stl/print/` are generated: run
  `bash case/export.sh` after changing the OpenSCAD source and
  `python3 case/validate.py`.
- The committed images in `case/renders/` are generated by
  `bash case/render.sh` (OpenSCAD + Pillow); the app screenshots by
  `python3 -m cardcam --demo`.
- app source targets Python 3.11; the desktop demo needs only NumPy and
  Pillow (pygame and picamera2 are optional on-device extras).

## Licence and trademarks

The code is provided as-is for personal use. M5Stack, Cardputer, Bambu Lab
and X2D are trademarks of their respective owners; this is an unofficial
hobby project. The film names refer to Fujifilm's look family; the LUTs are
original approximations.

## More documentation

- [docs/design.md](docs/design.md) — device dimensions, concept, clearances
- [docs/print.md](docs/print.md) — X2D profile, plate layout, supports
- [docs/assembly.md](docs/assembly.md) — step-by-step build, no electronics
- [docs/panel.md](docs/panel.md) — mechanical key panel, trim and test
- [docs/bom.md](docs/bom.md) — the full BOM
- [app/README.md](app/README.md) — app, controls, film maths, tests
