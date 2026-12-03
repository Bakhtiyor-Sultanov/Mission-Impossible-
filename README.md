# Micro Drone — built from scratch

A palm-sized quadcopter built from individual components: my own motor-driver board, my own wiring, my own flight code. No off-the-shelf flight controller, no copied firmware.

<img src="media/photos/17-3d-printed-frame.jpg" width="420" alt="The drone on its 3D-printed frame, on the lab bench">

> 🏁 **Nov 28, 2026 — first flight under its own power**
>
> <a href="media/videos/v17-first-flight.mp4"><img src="media/thumbs/v17-first-flight.jpg" width="240" alt="First flight"></a>
>
> 📹 Video: _link coming soon_ · 📓 Full story: [BUILD_LOG.md](BUILD_LOG.md) · 💥 Everything that went wrong: [FAILURES.md](FAILURES.md)

## Why

1. **Learn by building.** I want to understand every layer of a drone — power electronics, sensors, control — instead of flashing someone else's firmware.
2. **A platform for reinforcement learning.** Once it flies on a classic PID controller, the next step is to train a control policy in simulation (PyFlyt / Gymnasium) and run it on the ESP32-S3 on board. Long-term goal: a drone that recovers from hits and can land after losing a motor.

## Where it is now (Dec 3, 2026)

- ✅ Self-built 4-channel MOSFET motor driver on a 4×4 piece of perfboard
- ✅ Gyro + accelerometer angle (complementary filter), MPU's built-in low-pass filter on
- ✅ PID on roll and pitch with throttle-dependent gains (TPA, derived on paper); P + I on yaw
- ✅ Phone remote: the drone runs its own Wi-Fi and a web page with a joystick, throttle + yaw, STOP, live PID sliders and a calibrate button
- ✅ Runs on battery with 55 mm props, top throttle (80%) without the board rebooting
- 🏁 **First flight (Nov 28)** on a slack safety line, holding level
- 🏁 **First free flight (Dec 3)** — no string, hard to control, but it flies
- ⬜ Clean takeoff (I term off until liftoff), D-term filter, a steady hover on video
- ⬜ Rewrite the flight code from scratch, on my own
- ⬜ 5 V boost module for the board → back to 75 mm props
- ⬜ RL policy trained in simulation, deployed on the drone

## Hardware

| Part | Choice | Why |
|---|---|---|
| Flight computer | Seeed XIAO ESP32-S3 | Tiny (~2 g), battery pads, memory for TinyML later |
| IMU | MPU6050 (GY-521) | Accelerometer + gyroscope over I2C |
| Motor drivers | 4× AO3400A MOSFET + SS34 diode + 10 kΩ, on one 4×4 perfboard | Replaced DRV8833 modules, which lost almost half the thrust on 1S (see below) |
| Motors | 4× 8520 coreless brushed (2 CW, 2 CCW) | Standard for micro quads, ~5.1 g each |
| Propellers | 55 mm now; 75 mm drew too much current (see FAILURES #25) | |
| Battery | 1S LiPo, 15.5 g (measured) | 3.7 V, PH2.0 connector |
| Bulk capacitor | 1000 µF 10 V | Absorbs voltage dips when motors start |

Details: [driver board](docs/driver-board.md) · [wiring](docs/wiring.md) · [parts list](docs/BOM.md) · [frame files](cad/)

### The thrust test that changed the design

One 8520 motor + 55 mm prop, measured on a kitchen scale:

| Driven by | Thrust |
|---|---|
| DRV8833 module (parallel mode) | ~20 g |
| Battery directly | ~35 g |
| MOSFET (IRLB8721 bench test) | 33 g (charged), 27–28 g (low battery) |

On a 3.7 V battery, a fraction of an ohm inside the driver costs almost half the thrust. So I designed my own driver with one low-resistance MOSFET per motor.

## Software

MicroPython on the ESP32-S3. The flight loop may move to C++ later for speed.

| File | What it does |
|---|---|
| [firmware/motor_test.py](firmware/motor_test.py) | Spin one motor at a throttle % typed in the terminal |
| [firmware/motors_manual.py](firmware/motors_manual.py) | Four motors, `20 0 0 0` style input |
| [firmware/motors_sequence.py](firmware/motors_sequence.py) | Spin motors one after another (check numbering and direction) |
| [firmware/mpu6050_read.py](firmware/mpu6050_read.py) | Print acceleration (g), rotation (°/s), temperature |
| [firmware/i2c_scan_debug.py](firmware/i2c_scan_debug.py) | Find the sensor when `ENODEV` shows up |
| [firmware/gyro_angle.py](firmware/gyro_angle.py) | Gyro calibration + tilt angle from rotation rate |
| [firmware/pid_one_axis.py](firmware/pid_one_axis.py) | PID on one axis, two motor outputs, anti-windup |
| [firmware/pid_4motors.py](firmware/pid_4motors.py) | Roll + pitch PID mixed into four motors, safety stops, status LED |
| [firmware/main.py](firmware/main.py) | **Current flight code.** Complementary filter, roll/pitch PID with TPA, yaw P + I, own Wi-Fi + phone remote in the browser (joystick, throttle + yaw, STOP, live PID sliders, calibrate button), link-loss failsafe |

How the PID works, with numbers: [docs/PID_NOTES.md](docs/PID_NOTES.md)

## Weight budget

| Item | g |
|---|---|
| 4× motor (measured 5.1 g each) | 20.4 |
| Battery (measured) | 15.5 |
| XIAO ESP32-S3 (measured) | 2.0 |
| MPU6050 (measured) | 2.0 |
| Driver board with diodes and resistors (measured) | 1.4 |
| Frame (3D-printed v1, PLA — from the model) | ~6.2 |
| Props, capacitor, wires | ~5 |
| **Total (estimate)** | **~52–55** |
| **Measured, fully built (Nov 23)** | **58** |

The real drone came out 3–6 g heavier than the estimate — wires, solder and hot glue add up. With ~33 g per motor on a charged battery that's ~132 g of thrust for 58 g: **about 2.3 : 1**. On a tired battery (~27–28 g per motor) it drops to **~1.9 : 1** — still flyable, but with little margin.

<img src="media/photos/21-weight-budget-whiteboard.jpg" width="260" alt="Weight and thrust budget on a whiteboard">

## Videos

In order. Tap a picture to watch.

<table>
<tr><td align="center" valign="top"><a href="media/videos/v01-first-motor-spin.mp4"><img src="media/thumbs/v01-first-motor-spin.jpg" width="200" alt="First motor spinning"></a><br><b>First motor spinning</b><br>Nov 14</td><td align="center" valign="top"><a href="media/videos/v08-mpu6050-work.mp4"><img src="media/thumbs/v08-mpu6050-work.jpg" width="200" alt="First MPU6050 readings"></a><br><b>First MPU6050 readings</b><br>Nov 16</td><td align="center" valign="top"><a href="media/videos/v03-thrust-test-on-scale.mp4"><img src="media/thumbs/v03-thrust-test-on-scale.jpg" width="200" alt="Thrust test on a kitchen scale"></a><br><b>Thrust test on a kitchen scale</b><br>~Nov 17</td></tr>
<tr><td align="center" valign="top"><a href="media/videos/v05-driver-board-testing.mp4"><img src="media/thumbs/v05-driver-board-testing.jpg" width="200" alt="Testing my driver board"></a><br><b>Testing my driver board</b><br>Nov 19</td><td align="center" valign="top"><a href="media/videos/v07-cardboard-motor-sequence.mp4"><img src="media/thumbs/v07-cardboard-motor-sequence.jpg" width="200" alt="Motors one by one"></a><br><b>Motors one by one</b><br>~Nov 20</td><td align="center" valign="top"><a href="media/videos/v12-cardboard-props-spinning.mp4"><img src="media/thumbs/v12-cardboard-props-spinning.jpg" width="200" alt="Props on, cardboard frame"></a><br><b>Props on, cardboard frame</b><br>~Nov 20</td></tr>
<tr><td align="center" valign="top"><a href="media/videos/v15-one-axis-wire-rig.mp4"><img src="media/thumbs/v15-one-axis-wire-rig.jpg" width="200" alt="One-axis wire stand"></a><br><b>One-axis wire stand</b><br>Nov 24</td><td align="center" valign="top"><a href="media/videos/v16-phone-remote-in-browser.mp4"><img src="media/thumbs/v16-phone-remote-in-browser.jpg" width="200" alt="The browser remote"></a><br><b>The browser remote</b><br>Nov 26</td><td align="center" valign="top"><a href="media/videos/v13-yaw-tuning-on-string.mp4"><img src="media/thumbs/v13-yaw-tuning-on-string.jpg" width="200" alt="Working on yaw"></a><br><b>Working on yaw</b><br>Nov 26</td></tr>
<tr><td align="center" valign="top"><a href="media/videos/v14-steady-on-55mm-props.mp4"><img src="media/thumbs/v14-steady-on-55mm-props.jpg" width="200" alt="55 mm props, short string"></a><br><b>55 mm props, short string</b><br>Nov 28</td><td align="center" valign="top"><a href="media/videos/v17-first-flight.mp4"><img src="media/thumbs/v17-first-flight.jpg" width="200" alt="🏁 First flight"></a><br><b>🏁 First flight</b><br>Nov 28</td></tr>
</table>

<details><summary>What's in each video</summary>

- **First motor spinning** (Nov 14) — The first time a motor spun from my own code: XIAO ESP32-S3 → DRV8833 → 8520 motor with a prop.
- **First MPU6050 readings** (Nov 16) — The MPU6050 on a breadboard; I move it and acceleration, rotation and temperature change live in the terminal.
- **Thrust test on a kitchen scale** (~Nov 17) — Motor pushing on the scale — the number is the thrust. Showed the DRV8833 was losing almost half of it.
- **Testing my driver board** (Nov 19) — The finished 4-channel board with the multimeter: checking connections and channels before the motors go on.
- **Motors one by one** (~Nov 20) — On the cardboard frame: which number is which corner, which way each motor spins.
- **Props on, cardboard frame** (~Nov 20) — Same frame with props and battery — do the motors and wires hold up under real load.
- **One-axis wire stand** (Nov 24) — The drone on a wire between two bottles, PID running. Only one axis can move.
- **The browser remote** (Nov 26) — The drone's own Wi-Fi and web page: throttle bar, joystick, STOP, PID sliders.
- **Working on yaw** (Nov 26) — 75 mm props, hanging from a string in the kitchen, while adding the yaw controller.
- **55 mm props, short string** (Nov 28) — After switching to 55 mm props: much calmer on a short string held by hand.
- **🏁 First flight** (Nov 28) — Battery only, phone remote, a slack safety line overhead. Lifts itself, holds level, drifts slowly — no position sensors yet.

</details>

## Photos

| Day one: the plan | My 4-channel driver (1.4 g) | PID on a whiteboard |
|---|---|---|
| <img src="media/photos/20-notebook-plan.jpg" width="220"> | <img src="media/photos/14-driver-board-top.jpg" width="220"> | <img src="media/photos/10-pid-whiteboard.jpg" width="220"> |
| **Breadboard prototype** | **MOSFET bench test** | **Cardboard frame vs the model** |
| <img src="media/photos/01-breadboard-drv8833-four-motors.jpg" width="220"> | <img src="media/photos/05-irlb8721-bench-test.jpg" width="220"> | <img src="media/photos/16-cardboard-frame.jpg" width="220"> |

More in [media/](media/).

## Credits

- The idea of making tiny single-MOSFET motor drivers came from MaxImagination's YouTube video *"Guide to making TINY Brushed Motor Drivers with MOSFETs"*. The 4-channel pinwheel layout on 4×4 holes is my own.
- Built at the NYU Shanghai fab lab. Mine: the circuits, the soldering, the thrust tests, the PID, mixer, yaw and TPA derivations and the core of the flight loop. Claude was my tutor along the way: it explained the theory, helped me debug, made the 3D frame model and wrote these docs from my notes, the phone remote (Wi-Fi, web page, WebSocket), the calibrate button and the yaw-I fixes.

## What I learned so far

Power electronics (low-side MOSFET switch, flyback diodes, gate pull-downs, why resistance matters at 3.7 V), reading datasheets, soldering SMD parts on perfboard, I2C, PWM, gyro calibration and drift, numerical integration and derivatives, PID from first principles, motor mixing for a quadcopter — and that a multimeter check before plugging in the battery saves hours.
