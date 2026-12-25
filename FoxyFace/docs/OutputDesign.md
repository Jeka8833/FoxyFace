# FoxyFace output through BlendshapeRouter

## Idea

The user does not configure anything: start FoxyFace, start your program, the face moves.
FoxyFace finds the programs and decides where to send by itself. The window is there to see the state,
to turn something off or to check an avatar.

The library completely replaces the previous sending to VRCFT. There is no second way of sending.

## What the user sees

Main window: the `VRCFT` column is now `Output`. It has the PPS, the status (`Sending: 2`, `Searching`, `Error`)
and the buttons `Auto Run` and `Settings`.

`Settings` opens the `Output` window with three tabs.

### Programs

| Program | Default | How it is found |
|---|---|---|
| VRChat, ChilloutVR | on | automatically |
| VRCFaceTracking (FoxyFace and MeowFace modules) | on | automatically |
| Warudo and other iFacialMocap receivers | on | when a program on this computer has opened port 49983 |
| Unreal Engine (Live Link Face) | on | when the editor has opened port 11111 |

Every row has a check box and a status in plain words: what is connected, or what to do to connect it.
Below is a single choice, `Smoothing`: Off, Light, Strong.

Everything that is rarely needed is hidden under `More options`: manual addresses, an iFacialMocap receiver on another
device, the Live Link name, Project Babble modules. Settings are applied at once, there is no "Save" button.

### Check

Checks any connection: a list of outputs, and the `Test` button moves one output by itself, without the camera.
`Works, Next` and `Doesn't Work, Next` let the user go through the whole avatar in order. An output with two sides
(for example, cheek puffed out and sucked in) can be expanded, and each side can be turned off separately.
For VRChat the choice is saved separately for each avatar, in the file `configs/vrchat/<avatar id>.json` next to
`config.json`: it can be copied or given to someone else. For other programs the choice is in `config.json`.

### Details

Counters and the library log for bug reports.

## Rules that work without the user

1. **VRChat gets the face in only one way.** If VRCFaceTracking is connected, direct sending to VRChat
   is paused: two senders make the face jump. When VRCFaceTracking is closed, direct
   sending comes back. So everything works as before for existing users.
   To send directly while VRCFaceTracking is open, just clear its check box.
2. **On this computer we send only to those who listen.** UDP does not tell whether there is a receiver, so
   FoxyFace looks at the system's list of open ports. There are no useless packets, and the status is honest.
3. **Other computers only with permission.** A program found in the network is shown with an `Allow` button.
   The face is not sent there until it is pressed.
4. **What FoxyFace does not track, it does not send.** If the eyes are turned off in Processing, their parameters
   are left out for VRChat and VRCFaceTracking, and another program can control them.
5. **The head position** is sent to iFacialMocap and MeowFace only after calibration: before that it is a coordinate
   in the camera image, not an offset.

## What is used from the library

| Feature | Where |
|---|---|
| All 6 protocols, discovery and connection by address | Programs |
| Connection filter | rule 3 |
| Settings per avatar, disabling outputs and their halves | Check, rule 4 |
| Calculation modes | VRChat: `Smooth`, can be changed in Check. The others: `Graph`, the FoxyFace input is already in the ARKit format |
| The filters `noise_filter`, `rotation_one_euro` | Smoothing |
| Output test | Check |
| Events, log, counters | statuses, Details |

Not used on purpose: `calibration` and `curve` (FoxyFace already has its own calibration), `gain` and `drift`
(the default values fit, and users would not understand them), reading and writing arbitrary OSC addresses
and `VrchatCalculator` (FoxyFace does not need them).

## Code

| File | Role |
|---|---|
| `config/schemas/core/RouterConfig.py` | settings. The VRCFT address stays in `SocketConfig`, no migration is needed |
| `config/AvatarConfigManager.py` | avatar files in `configs/vrchat` |
| `stream/router/RouterFrameEncoder.py` | turns a FoxyFace frame into library parameters |
| `stream/router/LocalPorts.py` | who listens on UDP on this computer |
| `pipline/RouterPipeline.py` | two threads: sending frames, and control (every 0.5 s it brings the connections in line with the settings) |
| `ui/windows/RouterWindow.py` | the Output window |
