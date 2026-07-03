# Zendure Export Guard

A deliberately narrow Home Assistant integration: it does **one**
thing - keep grid export near a configurable target once your
Zendure batteries are full, by toggling each device's **Energy
Export** (`grid_reverse`) setting.

## What it does NOT do

- It does **not** control charge/discharge limits, AC mode, or
  anything else on your Zendure devices.
- It assumes Zendure's own **Manager** (running in `smart`/P1-matching
  mode) already handles normal charge/discharge distribution across
  your devices.
- It only ever acts once a battery reaches the configured "full" SoC
  threshold (default 99%). Below that, it leaves `grid_reverse` on
  "allow" for every device.

## How it decides

Each Zendure device's `grid_reverse` is a binary allow/forbidden
switch - it has no wattage target of its own. When multiple devices
are full at the same time, Export Guard approximates a target export
level by choosing **which combination** of full devices to leave on
"allow" (letting their current solar production keep flowing) versus
"forbidden" (curtailed to house need) - picking whichever
combination's combined (smoothed) solar production lands closest to
the configured target.

As production declines towards evening, the smoothed values fall
below the target and the algorithm naturally settles on "leave
everyone allowed" - no separate evening-specific rule is needed, it
falls directly out of the same distance-minimization logic.

## Requirements

- The [Zendure Home Assistant integration](https://github.com/Zendure/Zendure-HA)
  already set up, with its devices exposing `grid_reverse`,
  `electric_level`, and `solar_input_power` entities.
- Zendure's own Manager configured in `smart` (P1-matching) operation
  mode, so it handles charge/discharge automatically.

## Caveat

The actual firmware-level effect of `grid_reverse = forbidden` cannot
be fully verified from the Home Assistant integration's source alone
- it is forwarded to the device as-is. Treat this as best-effort, not
a guaranteed hard export cap.

## Status

Early development, version 0.1.0.
