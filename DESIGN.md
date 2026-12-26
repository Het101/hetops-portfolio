---
name: hetops.dev
description: A clay desk at night, wired to real production. Every object opens one part of the page.
colors:
  night: "#0c1622"
  night-2: "#121f2e"
  night-3: "#1b2b3e"
  bar: "#101b2a"
  paper: "#f4ecdc"
  paper-2: "#e9dec8"
  type: "#1b2230"
  type-2: "#4d5363"
  rust: "#a83f12"
  clay-orange: "#f08a55"
  mint: "#74d3ab"
  green-on-paper: "#1c6a4e"
  red: "#c9341f"
  alert: "#ef7a64"
typography:
  heading: { fontFamily: "Archivo", fontSize: "clamp(1.75rem, 3.2vw, 2.3rem)", fontWeight: 700, lineHeight: 1.06, letterSpacing: "-0.025em" }
  body: { fontFamily: "Archivo", fontSize: "16px", fontWeight: 400, lineHeight: 1.6 }
  data: { fontFamily: "JetBrains Mono", fontSize: "13px", fontWeight: 500 }
rounded: { sheet: "18px", control: "12px" }
---

# Design system: hetops.dev

## The idea

**The Night Shift.** Het's headquarters at night: a clay desk where everything he does has a place. Look around freely, click an
object, and the camera flies to it while a sheet of paper slides in with the words. Press the red button and something breaks: the
lights turn red, the dog barks, clay Het spins round to the screens, the cluster heals, and dawn comes up over the city.

It is always honest. The red button is a drill and says so; the same alarm goes off by itself when a real service is down or when
somebody is breaking the real lab.

## How it is made

- `scene/` builds the desk in Blender from code: `clay.py` (materials, shapes), `figures.py` (Het, his wife, the dog), `deck.py`
  (where everything stands), `art.py` with `art.html` and `pages.html` (everything printed or handwritten), `check.py` (fails if two
  things overlap or hide each other), `bake.py` (shapes and light for the browser). It never ships: the Dockerfile leaves it out.
- `assets/deck/` is what `bake.py` writes: `deck.bin` (shapes), `deck.json` (where things are), and three layers of light
  (night, alarm, dawn) that the browser mixes. **Shapes and light belong together: bake both or neither.**
- `deck.js` draws the desk and moves what moves. `screens.js` paints the three monitors from live data. `app.js` owns the page.
- `index.html` is a normal page with every word in it. Without WebGL, without JavaScript, with data saver on, or by choice
  ("Read it as a plain page"), it stays one. With the desk, each `<section>` becomes a sheet beside its object (`data-deck`).

## Adding something

1. A new tool: an `<article>` in `#work` with `data-line` (the hologram's caption) and `data-figure` (one of `FIGURE` in `deck.js`).
2. A release: an `<li>` at the top of `#log`. The tall screen shows the first five.
3. A new object: build it in `scene/deck.py`, run `check.py`, bake, give it a camera in `VIEWS` and a name in `NAMES`.

## Colour

- **Night** is the room and the ground of every other page. **Paper** is anything you read beside the desk.
- **The logo is a status light.** The H and its glow are green (`#10b981`) when all is well, orange while something is being fixed or only the lab is broken, red when something is down. Never use it as decoration in another colour.
- **Orange** is for what you press. On paper it darkens to rust `#a83f12` so text passes 4.5:1.
- **Mint** means live and healthy; on paper it is `#1c6a4e`. **Red** is the button, the alarm and real failures, nothing else.
- Lab tiers (`/lab` only) mean "this tier, healthy": web `#8fc0ff`, api mint, data `#9573ee`, jobs `#7f7a72`.

## Type, shape, motion

- Archivo for everything a person reads; JetBrains Mono only for commands, code and readings on a screen.
- Sheets have 18px corners, controls 12px. Buttons look pressed out of clay: a light top edge and a dark bottom one.
- Figures move twelve times a second, like clay on film. The camera and the paper move smoothly.
- Reduced motion: no flights, no flicker, no pulsing alarm; the camera cuts straight to each object.

## Rules

- One sheet at a time, beside its object, never over it.
- Everything on the desk is also in "Everything", as an ordinary link. Nothing is reachable only by clicking in the picture.
- No invented numbers. The screens show live data or say they have no answer.
- The figures are clay, modelled by hand from photos that stay private. No photo is ever published.
