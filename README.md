# Micro Drone — built from scratch

A palm-sized quadcopter built from individual components: my own motor-driver board, my own wiring, my own flight code. No off-the-shelf flight controller, no copied firmware.

<img src="media/photos/17-3d-printed-frame.jpg" width="420" alt="The drone on its 3D-printed frame, on the lab bench">

> 🏁 **Nov 28, 2026 — first flight under its own power:** [watch](media/videos/v17-first-flight.mp4)
>
> 📹 Video: _link coming soon_ · 📓 Full story: [BUILD_LOG.md](BUILD_LOG.md) · 💥 Everything that went wrong: [FAILURES.md](FAILURES.md)

## Why

1. **Learn by building.** I want to understand every layer of a drone — power electronics, sensors, control — instead of flashing someone else's firmware.
2. **A platform for reinforcement learning.** Once it flies on a classic PID controller, the next step is to train a control policy in simulation (PyFlyt / Gymnasium) and run it on the ESP32-S3 on board. Long-term goal: a drone that recovers from hits and can land after losing a motor.

## Where it is now (Nov 28, 2026)

- ✅ Self-built 4-channel MOSFET motor driver on a 4×4 piece of perfboard
- ✅ Gyro + accelerometer angle (complementary filter), MPU's built-in low-pass filter on
- ✅ PID on roll and pitch, P on yaw — the drone holds level and no longer spins
- ✅ Phone remote: the drone runs its own Wi-Fi and a web page with a joystick, throttle, STOP and live PID sliders
- ✅ Runs on battery with 55 mm props, top throttle (80%) without the board rebooting
- 🏁 **First flight (Nov 28):** took off on battery from the phone remote, on a slack safety line, held itself level — hovers at ~56% motor power on a tired battery
- 🔧 PID tuning (close, not final) — see [FAILURES #24–29](FAILURES.md)
- ⬜ 5 V boost module for the board → back to 75 mm props
- ⬜ TPA, D-term filter, first free hover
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
| [firmware/main.py](firmware/main.py) | **Current flight code.** Complementary filter, roll/pitch PID + yaw, own Wi-Fi + phone remote in the browser (joystick, STOP, live PID sliders), link-loss failsafe |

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

Click a title to watch.

- 🏁 **[First flight](media/videos/v17-first-flight.mp4)** — Nov 28, late at night in the lab. Battery only, throttle from the browser remote, a slack safety line tied to a frame overhead. It lifts itself, holds level and drifts slowly — no position sensors yet ([why it drifts](FAILURES.md)).

- **[First motor spinning](media/videos/v01-first-motor-spin.mp4)** — The first time a motor spun from my own code: XIAO ESP32-S3 → DRV8833 → 8520 motor with a prop, MicroPython running on the laptop next to it.
- **[First MPU6050 readings](media/videos/v08-mpu6050-work.mp4)** — The MPU6050 on a breadboard. I move it by hand and the acceleration (g), rotation (°/s) and temperature change live in the ViperIDE terminal.
- **[Thrust test on a kitchen scale](media/videos/v03-thrust-test-on-scale.mp4)** — Motor with a prop on a holder, pushing on the scale — the number on the scale is the thrust. This test showed the DRV8833 was losing almost half of it (~20 g vs ~35 g).
- **[Testing my 4-channel driver board](media/videos/v05-driver-board-testing.mp4)** — The finished board on the bench with the multimeter next to it: checking the connections and the channels before the motors go on.
- **[Motors one by one on the cardboard frame](media/videos/v07-cardboard-motor-sequence.mp4)** — The motors spin in turn while I point at each one — checking which number is which corner and which way each motor spins.
- **[Props on, on the cardboard frame](media/videos/v12-cardboard-props-spinning.mp4)** — Same frame with props on and the battery on board — checking the motors and wires hold up with real load.
- **[The one-axis wire stand](media/videos/v15-one-axis-wire-rig.mp4)** — The drone threaded on a wire between two bottles, PID running, values printing on the laptop. Only one axis can move (Nov 24).
- **[Working on yaw](media/videos/v13-yaw-tuning-on-string.mp4)** — 75 mm props, hanging from a string in the kitchen, throttle from the browser remote, while I was adding the yaw controller ([FAILURES #27](FAILURES.md)) (Nov 26).
- **[The browser remote](media/videos/v16-phone-remote-in-browser.mp4)** — The drone's own Wi-Fi and web page: throttle bar, joystick, STOP, PID sliders (Nov 26).
- **[55 mm props, on a short string](media/videos/v14-steady-on-55mm-props.mp4)** — After switching to 55 mm props: hanging from a short string held by hand, it stays much calmer (Nov 28).

## Photos

| Day one: the plan | My 4-channel driver (1.4 g) | PID on a whiteboard |
|---|---|---|
| <img src="media/photos/20-notebook-plan.jpg" width="220"> | <img src="media/photos/14-driver-board-top.jpg" width="220"> | <img src="media/photos/10-pid-whiteboard.jpg" width="220"> |
| **Breadboard prototype** | **MOSFET bench test** | **Cardboard frame vs the model** |
| <img src="media/photos/01-breadboard-drv8833-four-motors.jpg" width="220"> | <img src="media/photos/05-irlb8721-bench-test.jpg" width="220"> | <img src="media/photos/16-cardboard-frame.jpg" width="220"> |

More in [media/](media/).

## Credits

- The idea of making tiny single-MOSFET motor drivers came from MaxImagination's YouTube video *"Guide to making TINY Brushed Motor Drivers with MOSFETs"*. The 4-channel pinwheel layout on 4×4 holes is my own.
- Built at the NYU Shanghai fab lab. Claude was my tutor along the way and helped with the drawings, these docs and parts of the code; the circuits, the soldering and the PID derivation are mine.

## What I learned so far

Power electronics (low-side MOSFET switch, flyback diodes, gate pull-downs, why resistance matters at 3.7 V), reading datasheets, soldering SMD parts on perfboard, I2C, PWM, gyro calibration and drift, numerical integration and derivatives, PID from first principles, motor mixing for a quadcopter — and that a multimeter check before plugging in the battery saves hours.
