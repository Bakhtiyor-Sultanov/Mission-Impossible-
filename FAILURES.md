# Failures

Everything that went wrong so far, in order. Each one: what happened → what it cost → what I learned. The full story is in [BUILD_LOG.md](BUILD_LOG.md).

## Hardware

**1. The board that didn't run my code** · Nov 14
The XIAO was still running its factory demo — MicroPython hadn't actually been flashed.
→ Reflash in bootloader mode: hold BOOT while plugging in.

**2. `Pin(0)` instead of `Pin(1)`** · Nov 14, again Nov 15
On the XIAO ESP32-S3, the pin labelled D0 is GPIO1. GPIO0 is the BOOT button. The motor did nothing.
→ Board labels are not GPIO numbers. Define the mapping once at the top of every file.

**3. Overheating driver** · Nov 14
One DRV8833 channel with a propeller got too hot to touch.
→ Parallel mode helped, but it was a sign the part was wrong for this job (see 6).

**4. Torn motor wires** · Nov 15 and many times after
The wires of these cheap motors tear out of the base. Re-soldering them there is the hardest joint on the whole drone.

<img src="media/photos/02-torn-motor-wires.jpg" width="260">

→ Glue the wires near the base. Never let a solder joint carry mechanical load.

**5. `ENODEV` — sensor not found** · Nov 16, again Nov 20
SDA and SCL swapped between code and wiring. Twice.
→ Run `i2c.scan()` first. If it's `[]`, swap the pins in code before touching the wires.

**6. The driver ate half the thrust** · ~Nov 17
20 g per motor through the DRV8833, 35 g straight from the battery. With four motors at 20 g the drone would barely lift itself.
→ At 3.7 V every fraction of an ohm matters. Check a part's resistance at your voltage, not just its current rating. Designed my own MOSFET driver (33 g).

**7. A multimeter that lied** · ~Nov 18
It showed `0.180 V AC` — it was on the AC range. Then the battery inside was dead.

<img src="media/photos/07-multimeter-set-to-ac.jpg" width="240">

→ Check the dial first. DC volts, continuity and diode mode are the three modes I actually use.

**8. Wrong propellers** · ~Nov 18
Ordered 65 mm, got 75 mm.
→ Kept them; to be compared with 55 mm on the scale.

**9. First SMD soldering** · ~Nov 18
Far too much solder, burnt flux, a probable short between pads.

<img src="media/photos/08-first-smd-solder-fail.jpg" width="280">

→ Less solder, more flux, 320–350 °C, clean with alcohol, continuity-check before power.

**10. Perfboard that snaps instead of cutting** · Nov 19
It cracks along the holes and can break through the piece you need.
→ Score several times along one row of holes, then snap. Keep a spare row (my board ended up 5×4).

**11. Ground that looked soldered but wasn't** · Nov 19
Nothing worked. The ESP32 ground didn't beep to the board's ground.
→ No common ground = the MOSFETs never open. Beep out every connection, don't trust how a joint looks.

**12. The forgotten plus wire** · Nov 19
Only motor 1 worked. The four + pads are in four different corners and aren't connected on the board.
→ Beep + to + on all four pads before plugging in the battery.

<img src="media/photos/23-plus-ring-wire.jpg" width="240" alt="The fix: an insulated wire looped around all four + pads">

**13. Not enough spare motors, and four hours of re-soldering** · ~Nov 20
Bought 6 motors (2 spares). The ones that broke were the opposite-direction ones, so almost all remaining motors spun the same way. Re-soldered the wrong motors, then the wrong ones again — late at night, sleepy. ~4 hours.
→ Buy spares of both directions. Mark each motor's direction before soldering. Don't solder tired.

**14. A 3D-printed frame that tore the wires** · ~Nov 22
Tight motor holes made the motors jump in; the wire channel squeezed the wires from below and bent them off the motor base. More re-soldering.
→ Hot-glue cushion under each motor. Frame v2: wires exit to the side, wider channels.

**15. "Is it dead?"** · ~Nov 22
On battery the XIAO shows no light at all. It was working fine — the red LED only means "charging".

## Code

**16. Code that didn't start by itself** · ~Nov 22
Saved under different file names; MicroPython only runs `boot.py` and `main.py` at power-up. An hour to figure out.

**17. 500 identical readings** · Nov 21
Read the sensor once, then appended that same value to the calibration list 500 times.
→ The line that reads the sensor must be inside the loop.

**18. Overwriting Python** · Nov 21
Named my variables `sum`, `len`, `time` — the next call to `sum()` or `time.sleep()` crashed.
→ Never reuse built-in names.

**19. A hand-lift measured as 300°** · Nov 21
The loop ran once a second, so one fast movement was counted as a whole second of rotation.
→ Read the gyro ~100 times a second and measure the real time between reads.

**20. 3° for a 90° tilt** · Nov 21
I was tilting around the wrong axis.
→ Tilt the board and watch which number changes — don't trust the arrows printed on it.

**21. The integral that wouldn't forget** · Nov 21–22
I didn't notice the I term was on. Tossing the board filled the piggy bank, and the motor powers stayed shifted afterwards.
→ That's what I does. Limit it (anti-windup) and reset it on the ground.

**22. Diagonal motors pushing together** · Nov 22
My first four-motor mixer gave motors 1 and 3 the same signs.
→ One axis is front vs back, the other left vs right; diagonals always get opposite corrections.

**23. Motors numbered differently in code and on the frame** · Nov 23
The code's comment said M1 is front-right and the numbering goes counter-clockwise. On the real frame it starts at another corner and goes clockwise. The mixer was right — every correction just went to the wrong motor, so the numbers looked like nonsense and I blamed the gyro and the PID first.
→ Label every motor on the frame with its number and pin. Check the mapping one motor at a time (`20 0 0 0`) before trusting any PID output. Fix the order in `PINS`, never the formulas.

## Tuning and flying (Nov 23–28)

**24. The wobble — the biggest problem so far** · Nov 23–28
The drone would hold level for a second, then start swinging on its own; push it and it swung even harder before settling. Two causes:
- **The filter trusted the accelerometer too much.** With `tau = 0.05` the angle came almost entirely from the accelerometer — and an accelerometer can't tell tilt from motion. Every swing looked like a tilt, the PID "corrected" it and pushed the swing further. (Earlier, on Nov 23, motor vibration in the accelerometer made it jump ±10° — the MPU's built-in 21 Hz filter fixed that.)
- **Battery voltage.** On 75 mm props the wobble was much worse; on 55 mm props it shrank a lot. See #25.

→ `tau = 1.0`: the gyro leads, the accelerometer only slowly removes drift. The self-excited wobble disappeared.

<a href="media/videos/v14-steady-on-55mm-props.mp4"><img src="media/thumbs/v14-steady-on-55mm-props.jpg" width="160"></a>

▶ Now: [55 mm props, on a short string held by hand — much calmer](media/videos/v14-steady-on-55mm-props.mp4) (Nov 28)

**25. The battery couldn't keep up** · Nov 24–28
On USB everything worked. On the battery alone the ESP32 rebooted somewhere around half throttle, and full throttle was out of reach. The 75 mm props pull so much current that the 1S battery sags below what the board needs — and the Wi-Fi radio adds its own current spikes. A 1000 µF capacitor on the BAT pads raised the limit a little, but didn't fix it.

<img src="media/photos/32-capacitor-on-bat-pads.jpg" width="260" alt="1000 µF capacitor soldered next to the XIAO, 75 mm props"> <img src="media/photos/33-55mm-props-capacitor-on-scale.jpg" width="260" alt="The drone with red 55 mm props; bags of 75 mm props in front">

→ Switched to 55 mm props: much less current, no reboots, full throttle from the phone, takeoff at ~60%. Still about 50/50 once the battery is getting low. Ordered a tiny 5 V boost module (SX1308) so the board gets its own steady 5 V, whatever the motors do to the battery.

**26. The test stand was lying** · Nov 24–25
The drone hung on a tight string and was tied to it; it bounced on the string, and the string pumped the swinging back in. On another day the USB cable was pulling it sideways so hard that the front motors had to run 17% higher than the rear just to stay level. Some of what I took for PID problems were really stand problems.

<img src="media/photos/29-one-axis-rig-on-wire.jpg" width="220" alt="One-axis rig: the drone on a wire stretched between two bottles"> <img src="media/photos/31-kitchen-string-rig.jpg" width="220" alt="The drone hanging from a string across the kitchen"> <img src="media/photos/34-prop-cuts.jpg" width="220" alt="Cuts on my hand from the props, the rig in the background">

→ A loose, non-stretchy string held from one point, no USB cable — and check the motor balance in the phone telemetry, not on the cable. (The props bite, too.)

<a href="media/videos/v15-one-axis-wire-rig.mp4"><img src="media/thumbs/v15-one-axis-wire-rig.jpg" width="160"></a>

▶ [The one-axis wire stand in action](media/videos/v15-one-axis-wire-rig.mp4) (Nov 24)

**27. Spinning around its own axis** · Nov 26
The drone slowly turned around the vertical axis and was almost impossible to control. Two motors spin clockwise, two counter-clockwise; their reaction torques only cancel if the thrusts are equal — and they never are.
→ Added a yaw controller: P on the gyro's rotation speed (`gz`), speeding up one diagonal pair and slowing the other. First try spun it *faster* — the gyro's sign was the opposite of what the mixer expected. One minus sign later, it stopped turning.

<a href="media/videos/v13-yaw-tuning-on-string.mp4"><img src="media/thumbs/v13-yaw-tuning-on-string.jpg" width="160"></a>

▶ [Working on yaw: 75 mm props, hanging on a string in the kitchen](media/videos/v13-yaw-tuning-on-string.mp4) (Nov 26)

**28. No phone control** · Nov 24–25
The ESP-Drone app on my iPhone never connected. I decoded its protocol (UDP + CRTP) and a test script did receive its packets, but the app kept saying "network not connected" even when the phone was on the drone's Wi-Fi.
→ Built my own remote: the drone runs its own Wi-Fi and serves a web page; Safari shows a joystick, a throttle bar, a STOP button and live PID sliders over a WebSocket. No packets for 0.5 s → throttle 0.

<a href="media/videos/v16-phone-remote-in-browser.mp4"><img src="media/thumbs/v16-phone-remote-in-browser.jpg" width="160"></a>

▶ [The remote in the browser, drone on the string](media/videos/v16-phone-remote-in-browser.mp4) (Nov 26)

**29. PID tuning takes forever** · ongoing
Every change to the hardware (props, battery, the stand) changes the right gains. Current values on 55 mm props: Kp 0.292, Ki 0.085, Kd 0.066, tau 1.0 — close, not final.

## Flying free (Dec 2–3)

**30. Wobbling only at high throttle** · Dec 2
Thrust grows like duty², so the same PID correction pushes ~2× harder at 70% than at 30%.
→ TPA: gains ×1 up to 30%, ×30/throttle above. Derived on paper — see [BUILD_LOG](BUILD_LOG.md).

**31. Fighting its own air** · Dec 2–3
Near the floor, a table or a wall, the prop wash bounces back and shoves the drone around.
→ Test away from surfaces; on takeoff, get through the first ~10 cm quickly.

**32. Yaw that never reached zero** · Dec 3
P-only yaw kept it turning at ~10 °/s: P needs an error to keep the motor pairs apart.
→ I on yaw, capped at 10%.

**33. "Level" that wasn't level** · Dec 3
Calibrated in my hand, then on a table that isn't level, then flew from a floor that isn't either.
→ Calibrate button on the phone, saved to the drone. Measure, turn 180°, measure, average.

**34. I filling up on the floor** · Dec 3
Above 15% throttle the I term was on while the drone still sat on the floor — at liftoff the motors were 34% vs 9% and it shot sideways.
→ I only above 38% throttle. To check.

### Still open
- At the 80% throttle cap the motors hit the ceiling and yaw control is lost
- I-on-the-floor fix to verify; a low-pass filter on the D term
- 75 mm props: waiting for the 5 V boost module (and maybe a battery with a real 30C+)
- MPU6050 is still held by hot glue — move it to foam tape
- Drifting sideways: normal without position sensors (ToF + optical flow later)

## Not filmed

Most of these happened at 2 a.m. and I didn't think to film them. From now on: film first, fix second.
