# Vision-Guided Pan-Tilt Laser Tracker

A webcam finds a balloon with a custom-trained YOLOv5s model, a PID loop turns the pixel error into pan/tilt angles, and an ESP32 moves two servos so that a laser stays on the target as it moves.

Engineering course project, ISI Ariana · spring 2026 · team leader: **Amen Allah Bayoudh**

## How it works

```mermaid
flowchart LR
    CAM["USB webcam<br/>640×480"] --> YOLO["YOLOv5s<br/>balloon detector"]
    YOLO --> BEST["Best detection<br/>above 70 % confidence"]
    BEST --> PID["PID per axis<br/>dead zone, anti-windup"]
    PID -- "T(x,y) over USB serial, 115200 baud" --> ESP["ESP32<br/>command parser"]
    ESP --> SX["Pan servo"]
    ESP --> SY["Tilt servo"]
```

1. **Detection** – `tracker/tracker.py` runs the model on every frame and keeps the most confident balloon above 70 %.
2. **Control** – the error between the balloon centre and the calibrated aiming point goes through one PID per axis (Kp 0.03, Ki 0.0003, Kd 0.008), with a 20-pixel dead zone, a clamped integral term and output limits of ±25° pan and ±20° tilt. When the target is lost for 30 frames, the turret drifts back to centre.
3. **Actuation** – the PC sends `T(x,y)` commands over serial. `esp32_servo_controller.ino` maps them around the physical centre (98° pan, 60° tilt), rejects anything out of range, and moves the servos instantly for tracking or with a cosine-eased ramp for manual `(x,y)` commands. `RESET` and `STATUS` commands help with calibration.

The overlay shows the crosshair, the box coloured by confidence, the line from aim point to target and the current servo coordinates.

## The model

- **Architecture:** YOLOv5s (Ultralytics), 640 px, batch 16, 120 epochs on a GPU.
- **Data:** a Roboflow balloon dataset export, about 1,400 augmented training images with one class, `balloon`. The dataset is not included here; [`training/data.yaml`](training/data.yaml) shows the expected layout.
- **Best epoch (92):** precision 0.91, recall 0.88, mAP50 0.92, mAP50-95 0.70.
- **Weights:** [`model/best.pt`](model/best.pt).

![Training curves](docs/images/training-curves.png)

A first YOLOv8n model was trained in an earlier iteration; this repository ships the later YOLOv5s run, whose metrics are shown above.

![Augmented training batch](docs/images/training-batch.jpg)

## Hardware

| Part | Role |
|---|---|
| PC with a CUDA GPU (training) and a USB webcam | Detection and control loop |
| ESP32 | Servo driver, serial command parser |
| 2 × hobby servos in a 3D-printed pan-tilt mount | Pan and tilt axes |
| Laser module | Pointer mounted on the tilt axis |

## Running it

```bash
cd tracker
pip install -r requirements.txt
python tracker.py          # set SERIAL_PORT at the top of the file first (COM3 on Windows, /dev/ttyUSB0 on Linux)
```

Flash `esp32_servo_controller/esp32_servo_controller.ino` with the ESP32Servo library, then open the serial monitor at 115200 baud to test with `(10,5)`, `RESET` or `STATUS` before running the tracker.

To retrain: put the Roboflow export next to `training/data.yaml` and run `python training/train.py`. `training/webcam_test.py` checks the model on a live webcam without the turret.

## Tuning notes

- The dead zone stops the turret from jittering around a target that is already centred.
- The integral term is clamped to the output range, so it cannot wind up while the target is out of reach.
- `CAMERA_OFFSET_X/Y` corrects the difference between where the camera looks and where the laser points.
