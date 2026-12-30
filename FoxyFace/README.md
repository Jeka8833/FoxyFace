<div align="center">
  <h1>FoxyFace</h1>
  <a href="https://pypi.org/project/foxyface">
    <img src="https://img.shields.io/pypi/pyversions/foxyface" />
  </a>
</div>

FoxyFace lets you control your avatar's face with your real face: in VRChat and in [apps](https://foxyface.jeka8833.pp.ua/docs/Programs/) that understand iFacialMocap or Live Link Face, for example Warudo and Unreal Engine. All you need is a computer and any camera. No webcam? Use [a phone or another computer as a camera](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/connection/Using-another-device-as-a-camera/).

**[Documentation](https://foxyface.jeka8833.pp.ua/docs/FirstSetup/)** · **[Download](https://github.com/Jeka8833/FoxyFace/releases/latest)** · **[What's new in v2](https://foxyface.jeka8833.pp.ua/docs/Whats-New/)** · **[Something does not work?](https://foxyface.jeka8833.pp.ua/docs/Troubleshooting/)**


## Almost complete facial tracking

![Example of Face Tracking](https://raw.githubusercontent.com/wiki/Jeka8833/FoxyFace/images/MainPage/Example.png)
<sub><sup>Face is taken from [FreePik](https://www.freepik.com/free-photo/medium-shot-woman-sticking-out-tongue_38162313.htm#fromView=keyword&amp;page=1&amp;position=45&amp;uuid=48e0b063-562f-4793-988c-3fb80cd0ca43&amp;query=Tongue+Out+Face), and [Yeenie](https://yoursmu.gumroad.com/l/yeenie) avatar is made by SMU</sup></sub>

FoxyFace tracks 81 of the 102 parameters of [Unified Expressions](https://docs.vrcft.io/docs/tutorial-avatars/tutorial-avatars-extras/unified-blendshapes), including the eyes and the head, which is 79%. [Here is a picture for every movement](https://blendshaperouter.jeka8833.pp.ua/reference/shapes/).

<details>
  <summary>Supported parameters</summary>
  <br/>

BrowInnerUpLeft, BrowInnerUpRight, BrowLowererLeft, BrowLowererRight, BrowOuterUpLeft, BrowOuterUpRight, BrowPinchLeft, BrowPinchRight, CheekPuffLeft, CheekPuffRight, CheekSquintLeft, CheekSquintRight, CheekSuckLeft, CheekSuckRight, EyeOpennessLeft, EyeOpennessRight, EyeSquintLeft, EyeSquintRight, EyeWideLeft, EyeWideRight, EyeXLeft, EyeXRight, EyeYLeft, EyeYRight, HeadPitch, HeadRoll, HeadX, HeadY, HeadYaw, HeadZ, JawForward, JawLeft, JawOpen, JawRight, LipFunnelLowerLeft, LipFunnelLowerRight, LipFunnelUpperLeft, LipFunnelUpperRight, LipPuckerLowerLeft, LipPuckerLowerRight, LipPuckerUpperLeft, LipPuckerUpperRight, LipSuckLowerLeft, LipSuckLowerRight, LipSuckUpperLeft, LipSuckUpperRight, MouthClosed, MouthCornerPullLeft, MouthCornerPullRight, MouthDimpleLeft, MouthDimpleRight, MouthFrownLeft, MouthFrownRight, MouthLowerDownLeft, MouthLowerDownRight, MouthLowerLeft, MouthLowerRight, MouthPressLeft, MouthPressRight, MouthRaiserLower, MouthRaiserUpper, MouthStretchLeft, MouthStretchRight, MouthUpperLeft, MouthUpperRight, MouthUpperUpLeft, MouthUpperUpRight, NoseSneerLeft, NoseSneerRight, TongueBendDown, TongueCurlUp, TongueDown, TongueFlat, TongueLeft, TongueOut, TongueRight, TongueRoll, TongueSquish, TongueTwistLeft, TongueTwistRight, TongueUp
</details>

<details>
  <summary>Unsupported parameters</summary>
  <br/>

> **Note:** The camera does not track these parameters, but FoxyFace still uses them if your avatar does not have some of the other blendshapes: they help to build the closest face.

EyePupilDiameterMMLeft, EyePupilDiameterMMRight, JawBackward, JawClench, JawMandibleRaise, LipSuckCornerLeft, LipSuckCornerRight, MouthCornerSlantLeft, MouthCornerSlantRight, MouthTightenerLeft, MouthTightenerRight, MouthUpperDeepenLeft, MouthUpperDeepenRight, NasalConstrictLeft, NasalConstrictRight, NasalDilationLeft, NasalDilationRight, NeckFlexLeft, NeckFlexRight, SoftPalateClose, ThroatSwallow
</details>

## What FoxyFace can do

- **[Move your avatar in VRChat](https://foxyface.jeka8833.pp.ua/docs/Programs/VRChat/)** without other programs. Just turn on OSC in the game.
- **[Work with other apps](https://foxyface.jeka8833.pp.ua/docs/Programs/)**: ChilloutVR, Resonite, Warudo, Unreal Engine, VRCFaceTracking and apps that understand iFacialMocap or Live Link Face. Several of them can get your face at the same time.
- **[Adapt to your avatar](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/ui/output/Check-Avatar/)**: turn off the movements that look bad, and FoxyFace replaces them with the closest ones that the avatar has.
- **[Adapt to your face](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/ui/calibration/Auto-Calibration/)** with the auto calibration.
- **[Remove trembling](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/ui/calibration/Filter-and-Curve/)** and change the sensitivity of every part of the face.
- **[Start your apps](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/ui/main/Start-Apps-Automatically/)** together with FoxyFace.

## How it works

![The camera, three neural networks, processing, and the output to apps](https://foxyface.jeka8833.pp.ua/images/v2/diagrams/HowItWorks.svg)

FoxyFace uses the [MediaPipe Face landmark detection](https://ai.google.dev/edge/mediapipe/solutions/vision/face_landmarker) neural network bundle, a small neural network that sees whether the tongue is out, and the neural network from [Project Babble](https://github.com/Project-Babble). [BlendshapeRouter](https://github.com/Jeka8833/BlendshapeRouter) sends the result to the apps.

## Installation

<details>
  <summary><b>Pre-compiled Binaries (Windows)</b></summary>
  <br/>

  This is the easiest way for Windows: you do not need Python, just download the archive, unzip it and run FoxyFace.
  - **[Download Latest Release](https://github.com/Jeka8833/FoxyFace/releases/latest)**
  <br/>
</details>

<details>
  <summary><b>Python Package (pip)</b></summary>
  <br/>

  You need Python 3.12, 3.13 or 3.14. Create a separate folder for FoxyFace and always start it from this folder: FoxyFace keeps its settings (`configs`) and the log (`latest.log`) in the folder from which you start it.

  It is recommended to set up a virtual environment first. Select your operating system below:

  <details>
    <summary><b>Windows</b></summary>
    <br/>

#### 1. Create and Activate Virtual Environment

```bash
python -m venv venv
venv\Scripts\activate
```

#### 2. Install and Run

```bash
pip install "foxyface[default]"
```

> **Note:** If you are running a Windows 10 version older than **10.0.19041 (20H1)**, you need to install the CPU-only version instead:
> ```bash
> pip install "foxyface[cpu]"
> ```

Run the application:
```bash
venv\Scripts\foxyface.exe
```
*(or just `foxyface` if the virtual environment is activated)*

  <br/>
  </details>

  <details>
    <summary><b>Linux</b></summary>
    <br/>

#### 1. Create and Activate Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

#### 2. Install

Choose the appropriate command based on your hardware/GPU:

* **NVIDIA:**
  ```bash
  pip install "foxyface[nvidia]" --extra-index-url https://download.pytorch.org/whl/cu126
  ```

* **AMD:**
  > ⚠️ You **must use Python 3.12**. All newer versions of Python will not work.
  ```bash
  pip install "foxyface[rocm]" --extra-index-url https://repo.radeon.com/rocm/manylinux/rocm-rel-6.4.4/
  ```

* **CPU only:**
  ```bash
  pip install "foxyface[cpu]"
  ```

#### 3. Run the application

```bash
venv/bin/foxyface
```
*(or just `foxyface` if the virtual environment is activated)*

  <br/>
  </details>

  <details>
    <summary><b>macOS</b></summary>
    <br/>

#### 1. Create and Activate Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

#### 2. Install and Run

```bash
pip install "foxyface[default]"
```

Run the application:
```bash
venv/bin/foxyface
```
*(or just `foxyface` if the virtual environment is activated)*

  </details>

  <br/>

</details>

<details>
  <summary><b>Development / From Source</b></summary>
  <br/>

  If you want to contribute or modify the source code:

#### 1. Clone the repository

Make sure to include submodules during cloning:
```bash
git clone --recurse-submodules https://github.com/Jeka8833/FoxyFace.git
cd FoxyFace/FoxyFace
```

#### 2. Set up a virtual environment

You can let your IDE (e.g., PyCharm, VS Code) automatically create and manage the virtual environment, or create one manually:

**Windows:**
```bash
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

#### 3. Install in editable mode

```bash
pip install -e ".[default,build]"
```

</details>

## First setup

These steps are the same for all apps and protocols. For VRChat there is a separate list in the next part.

1. Start FoxyFace and [choose the camera](https://foxyface.jeka8833.pp.ua/docs/FirstSetup/#step-2-choose-the-camera).
2. Start your app and turn on face tracking in it. [Here is what to do in every app](https://foxyface.jeka8833.pp.ua/docs/Programs/), and in short:
   - **iFacialMocap** (Warudo and other apps for VTubers): choose iFacialMocap as the face tracking. If the app asks for the IP address of the iPhone, write `127.0.0.1`.
   - **Live Link Face** (Unreal Engine and others): choose the subject `FoxyFace`.
3. FoxyFace finds the app by itself. Press **Settings** under the word **Output**: the card of your protocol must have a green dot.

For iFacialMocap and Live Link Face your character needs the 52 ARKit blend shapes, otherwise only the head moves.

## First setup for VRChat

You need [an avatar with face tracking](https://youtu.be/aitYy5H9YTM).

1. Start FoxyFace and [choose the camera](https://foxyface.jeka8833.pp.ua/docs/FirstSetup/#step-2-choose-the-camera).
2. **Turn on OSC in VRChat**: open the round menu, then **Options** > **OSC** > **Enabled**. It is off by default.
3. Turn on face tracking in the menu of your avatar. It is often off too.
4. The main window of FoxyFace must show **Status: Sending: 1**.

The same steps with pictures are in [Installation and First Setup](https://foxyface.jeka8833.pp.ua/docs/FirstSetup/).

## Make it better

The most important steps are first:

1. [Update the neural network Babble](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/ui/babble/Update-Babble-Model/). It tracks the cheeks and the tongue, and FoxyFace comes with an old version of it.
2. [Set up the rotation of the head](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/ui/vrcft/headrotation/Head-Rotation/).
3. [Do the auto calibration](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/ui/calibration/Auto-Calibration/).
4. [Check your avatar](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/ui/output/Check-Avatar/) and turn off the movements that look bad.
5. [Improve the light and the position of the camera](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/ui/camera/Camera-Settings/#improving-the-quality-of-facial-tracking).

## Do I still need VRCFaceTracking?

Most people do not. If it is installed, just do not start it. You need [VRCFaceTracking and the module FoxyFaceVRCFTInterface](https://foxyface.jeka8833.pp.ua/docs/Programs/VRCFaceTracking/) only if:

- VRChat works on [another computer](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/connection/Remoute-FoxyFace/). This is temporary.
- VRCFaceTracking gets a part of your face from another device, for example the eyes from a VR headset.

## Update

See [Update FoxyFace](https://foxyface.jeka8833.pp.ua/docs/FoxyFace/install-update-uninstall/Update-FoxyFace/).

## Help

- Press `F1` or the button **?** in any window of FoxyFace, and the page about this window opens.
- Look at [Something Does Not Work](https://foxyface.jeka8833.pp.ua/docs/Troubleshooting/).
- Write in [GitHub Issues](https://github.com/Jeka8833/FoxyFace/issues). [Here is what to add to your report](https://foxyface.jeka8833.pp.ua/docs/Troubleshooting/#report-a-problem).
