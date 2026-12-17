# Trackmania Webcam

Drive in Trackmania with your bare hands in front of a webcam. Hold an invisible steering wheel: the angle between your palms steers, closing your left hand accelerates, opening your right hand brakes, and holding your hands together restarts the map.

The hard part is not recognising hands. It is doing it fast enough that a racing game still feels playable, and knowing exactly where every millisecond goes.

![Settings and Controls tabs](docs/panel-settings-controls.png)

## How it works

- **Hand tracking:** MediaPipe Hand Landmarker finds 21 points per hand in every frame. Steering is the angle of the line between both palm centres, so it works the same with open or closed hands. Openness per hand is measured from finger-tip to knuckle distances, with hysteresis so a half-closed hand does not flicker between gas and no gas.
- **Smoothing without lag:** the angle goes through a One Euro filter, tuned with a simulation. Compared with a more conservative setting, it removes a full frame (33 ms) of lag on fast turns, and jitter on straights stays under half a degree. An optional prediction setting extrapolates the steering from hand speed to hide part of the camera delay.
- **Input the game believes:** on Linux the app creates a virtual Xbox 360 controller and a virtual keyboard with uinput (evdev). Steam, Proton and the game see real devices, so steering is analog and nothing depends on Wayland or X11. Steering goes to the analog stick, gas and restart to keys, and brake to the trigger or a key.
- **Pipeline on threads:** one thread only reads the camera and keeps the newest frame, another runs detection and sends the input, and the window is drawn last. A slow window never delays the game.

## Measuring the delay

The app shows the total delay and splits it into stages: waiting for the next frame, exposure, USB and driver, JPEG decoding, queue, hand detection, and wheel logic. Stages that can be measured are timed with the V4L2 buffer timestamp and the monotonic clock; the rest are calculated and labelled as such. A 10-second graph shows how the total moves while you play.

This made the real limits visible. At 30 fps the camera alone adds about 17 ms on average before any code runs, and only a faster camera lowers that. Measuring also uncovered a bug: the webcam silently reset its exposure when it started streaming. Now the app reapplies its settings after the first frame and reads them back to check.

![Every stage and setting explains itself](docs/panel-tooltip.png)

## Automatic tuning

An "Optimize" mode tries several resolutions and exposures while you drive normally. It keeps the one with the lowest delay that still sees your hands. Two details make it reliable:

- MediaPipe finds hands once and then tracks them, which is much easier. A dark setting can look perfect while tracking but fail as soon as a hand leaves the frame. So during tuning a second detector searches for the hands from scratch, and a setting only passes if it can find them.
- A setting that loses your hands is dropped at once, darker ones are skipped, and the app only switches when it gains at least 2 ms.

## Other details

- Fully bilingual interface (Spanish and English), switchable live.
- Every delay stage and every setting has an info button explaining what it does and whether it changes the delay.
- Keys and gestures can be remapped, and gas and brake gestures can be inverted.
- The camera never works without its window being visible.

## Built with

Python, MediaPipe, OpenCV, NumPy and evdev (uinput), on Linux.
