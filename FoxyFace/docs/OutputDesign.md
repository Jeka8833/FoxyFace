# FoxyFace output through BlendshapeRouter

## Idea

The user does not configure anything: start FoxyFace, start your program, the face moves.
FoxyFace finds the programs and decides where to send by itself. The window is there to see the state,
to turn something off or to check an avatar.

The library completely replaces the previous sending to VRCFT. There is no second way of sending.

## What the user sees

Main window: the `VRCFT` column is now `Output`. It has the PPS, the status (`Sending: 2`, `Searching`, `Error`)
and the buttons `Auto Run` and `Settings`.

`Settings` opens the `Output` window. It is one page without tabs, from the simple to the rare:

1. One sentence with the state (`Connected to VRChat`, `Looking for a program`, `Something does not work`)
   and what to do next. A beginner needs nothing else.
2. A card for every protocol. Its title is the protocol, the programs are in its status.
3. The card `Smoothing`: Off, Light, Strong, and the button `Fine Tuning`.
4. The button `Details for a Bug Report`.

Settings are applied at once, there is no "Save" button.

### Protocols

| Protocol | Programs | Default | How it is found |
|---|---|---|---|
| VRChat OSC | VRChat, ChilloutVR | on | automatically |
| FoxyFace, MeowFace | VRCFaceTracking with one of these modules | on | automatically |
| Babble | VRCFaceTracking with a module of Project Babble | off | when the module has opened port 8888 |
| iFacialMocap | Warudo and other receivers | on | when a program on this computer has opened port 49983 |
| LiveLink | Unreal Engine | on | when the editor has opened port 11111 |

Every card has a switch and a status in plain words: what is connected, or what to do to connect it.
`Settings` in the card shows what is rarely needed: manual addresses, an iFacialMocap receiver on another device,
the Live Link name.

### Check

The button `Check` of a card opens a window that asks one question at a time: `Does v2/JawOpen move?`. FoxyFace moves
this parameter by itself, without the camera, and the answer is `Yes, Next` or `No, Turn It Off`.

A wrong answer is easy to correct: `Back` tests the previous parameter again, and after the answer the check returns to
where it was. `Test` in the list does the same with any parameter, also after the check and also with one that is off:
then the answer `Yes, Turn It On` turns it on.

Below is the list of all parameters. A parameter with two sides (for example, cheek puffed out and sucked in) can be
expanded, and each side can be turned off separately.

`Advanced` has what a parameter does when it is off, the calculation mode and the speed limit.

For VRChat the choice is saved separately for each avatar, in the file `configs/vrchat/<avatar id>.json` next to
`config.json`: it can be copied or given to someone else. For other programs the choice is in `config.json`.

### Fine Tuning

Opens `Manual Calibration`. The button `Filter and Curve` of a parameter has everything that changes its movement:

- **Filter**: `Common` (the choice of the card `Smoothing`), off, noise filter or One Euro with all its values.
- **Curve** (the activation function): ready ones like `Dead Zone`, `S-Curve`, `Switch`, or own points that are moved with
  the mouse. The plot shows the live value before and after.
- `Copy`: everything to the other side of the face, or only the filter to all parameters. `Reset`.

The order is calibration, filter, curve. The filter is before the curve because a steep curve makes noise stronger.
The head and each eye turn as a whole, so all their axes have one filter, and a gain in place of the curve.
The setting is saved at the first axis: `HeadPitch`, `EyeXLeft`, `EyeXRight`.

The library calculates the preview too, so the window shows exactly what the programs get.

### Details for a Bug Report

State, counters and the library log, and one button that copies everything.

## Rules that work without the user

1. **VRChat gets the face in only one way.** If VRCFaceTracking is connected, direct sending to VRChat
   is paused: two senders make the face jump. When VRCFaceTracking is closed, direct
   sending comes back. So everything works as before for existing users.
   To send directly while VRCFaceTracking is open, turn off the cards `FoxyFace, MeowFace` and `Babble`.
2. **On this computer we send only to those who listen.** UDP does not tell whether there is a receiver, so
   FoxyFace looks at the system's list of open ports. There are no useless packets, and the status is honest.
3. **Other computers only with permission.** A program found in the network is shown with an `Allow` button.
   The face is not sent there until it is pressed.
4. **What FoxyFace does not track, it does not send.** If the eyes are turned off in Processing, their parameters
   are left out for VRChat and VRCFaceTracking, and another program can control them.
5. **The head position** is sent to iFacialMocap and MeowFace only after calibration: before that it is a coordinate
   in the camera image, not an offset.

## The way of a frame

MediaPipe, MediaPipe Tongue and Babble work with their own speed. Each of them gives a frame only with its own new
values, and this frame goes alone through the mixer, the calibration and into the router:

1. **One measurement goes through its filter once.** Frames wait in a queue, they are not merged, and old values are not
   added to a new frame. The library itself keeps the last value of every parameter.
2. **One parameter has one tracker.** Many parameters come from several trackers. The mixer takes only the selected one,
   the values of the others do not reach the router.
3. **No data is not 0.** A parameter that no tracker gives is not sent to the router. If a tracker has stopped and the
   others work, its parameters are cleared after 1 second. If all of them stop, the last face stays.
4. **The time only grows**, the library needs it for all sources together. A frame has the time of its image. MediaPipe
   Tongue and Babble finish after MediaPipe, sometimes after its next frame. Such a late frame gets the last time plus
   the real time that has passed, so One Euro sees correct steps between the values.

## What is used from the library

| Feature | Where |
|---|---|
| All 6 protocols, discovery and connection by address | Programs |
| Connection filter | rule 3 |
| Settings per avatar, disabling outputs and their halves | Check, rule 4 |
| Calculation modes, `gain`, `drift` | VRChat: `Smooth`, can be changed in Check, `Advanced`. The others: `Graph`, the FoxyFace input is already in the ARKit format |
| The filters `noise_filter`, `one_euro`, `rotation_one_euro` | Smoothing, Fine Tuning |
| `curve`, and `rotation_calibration` for the gain of a rotation | Fine Tuning |
| `VrchatCalculator` | the preview in Manual Calibration |
| Output test | Check |
| Events, log, counters | statuses, Details for a Bug Report |

Not used on purpose: `calibration` (FoxyFace already has its own calibration), reading and writing arbitrary OSC
addresses (FoxyFace does not need them).

## Code

| File | Role |
|---|---|
| `config/schemas/core/RouterConfig.py` | settings. The VRCFT address stays in `SocketConfig`, no migration is needed |
| `stream/postprocessing/calibration/ResponseOption.py` | the filter and the curve of one parameter, in `ProcessingConfig.response` |
| `config/AvatarConfigManager.py` | avatar files in `configs/vrchat` |
| `stream/postprocessing/BlendShapeTimeline.py` | the time of frames, drops the ones older than 1 second |
| `stream/router/RouterFrameEncoder.py` | turns a frame of one tracker into library parameters |
| `stream/router/RouterInput.py` | gives the frames to the router or to the preview, clears lost parameters |
| `stream/router/RouterChain.py` | turns the filters and curves of the settings into chains of the library |
| `stream/router/ResponsePreview.py` | the same chains for the preview |
| `stream/router/LocalPorts.py` | who listens on UDP on this computer |
| `pipline/RouterPipeline.py` | two threads: sending frames, and control (every 0.5 s it brings the connections in line with the settings) |
| `ui/windows/RouterWindow.py` | the Output window |
| `ui/windows/OutputCheckWindow.py`, `ui/windows/OutputDetailsWindow.py` | Check, Details for a Bug Report |
| `ui/widgets/ResponseWidget.py` | Filter and Curve in Manual Calibration |
