# 🎮 Virtual Steering Wheel

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![OpenCV](https://img.shields.io/badge/OpenCV-4.x-green.svg)
![MediaPipe](https://img.shields.io/badge/MediaPipe-Latest-orange.svg)

A computer vision-based virtual steering wheel that lets you control any racing or driving game using just your hands and a webcam. No extra hardware, no physical steering wheel required!

By tracking your hand movements with MediaPipe and mapping them to keyboard inputs (left and right arrow keys), this script acts as an emulator for a physical steering wheel.

---
## Output 
<img width="988" height="790" alt="image" src="https://github.com/user-attachments/assets/99790134-d348-4084-89d9-9f13eab03206" />

## 🚀 Features

- **No Hardware Required**: Uses your built-in or external webcam.
- **Low Latency**: Optimized for real-time tracking (runs smoothly at 60 FPS on decent hardware).
- **HUD Interface**: A cyberpunk-themed Heads-Up Display showing your steering angle, active keys, and telemetry.
- **Customizable**: Easy to adjust dead zones, sensitivity, and visual aesthetics.
- **Universal Compatibility**: Works with any game that uses the Left and Right arrow keys for steering (e.g., Trackmania, browser racing games, Hill Climb Racing, etc.).

---

## 🛠️ Prerequisites

Ensure you have the following installed on your system:
- **Python 3.9** or higher
- A working webcam

---

## 📦 Installation

1. **Clone or Download the Repository:**
   ```bash
   git clone https://github.com/yourusername/virtual-steering-wheel.git
   cd virtual-steering-wheel
   ```
*(Or simply extract the downloaded ZIP folder)*

2. **Install Dependencies:**
   It is recommended to use a virtual environment, but you can install directly via pip:
   ```bash
   pip install mediapipe opencv-python pynput numpy
   ```

---

## 🎮 Usage

1. **Run the script:**
   ```bash
   python steering_wheel.py
   ```
2. **Play:**
   - Hold both fists up toward the camera, mimicking a grip on a steering wheel.
   - Tilt your hands left or right to steer.
   - The script will automatically press the `← LEFT` and `→ RIGHT` arrow keys.
   - Drop your hands out of the frame to immediately release all keys.

3. **Quit:**
   - Press **`Q`** or **`ESC`** while focused on the camera window to exit.

---

## ⚙️ Configuration

You can tweak the behavior of the steering wheel by modifying the constants at the top of `steering_wheel.py`:

| Setting | Default | Description |
| --- | --- | --- |
| `CAMERA_INDEX` | `0` | `0` for default webcam, `1` or `2` for external USB cameras. |
| `DEAD_ZONE_DEG` | `12` | Angle (in degrees) required before steering activates. Prevents jitter. |
| `SOFT_ZONE_DEG` | `25` | Angle for full steering input. |
| `FLIP_CAMERA` | `True` | Mirrors the camera feed (selfie view). Set to `False` if using an external non-mirrored camera. |
| `GRACE_FRAMES` | `8` | Number of frames to wait when hands are lost before releasing the keys. |

---

## 🖥️ Operating System Notes

### Windows
- **Setup**: Works out of the box using `cv2.CAP_ANY`. 
- **Permissions**: If Windows Security prompts for camera access, click **Allow**.

### macOS
- **Setup**: Apple Silicon (M1/M2) and Intel Macs are supported. The script automatically uses `cv2.CAP_AVFOUNDATION`.
- **Permissions**: You **must** grant Camera permissions to your Terminal or Python launcher (`System Settings` → `Privacy & Security` → `Camera`).

---

## 🔧 Troubleshooting

- **`[ERROR] Cannot open camera`**: Ensure no other application (like Zoom or Discord) is using the webcam. Change `CAMERA_INDEX` to `1` or `2`.
- **Steering feels reversed**: Change `FLIP_CAMERA = False` in the configuration.
- **Keys get stuck**: Ensure your hands completely leave the camera frame to trigger the auto-release (takes roughly 8 frames).
- **Lag or Low FPS**: Make sure your room is well-lit. MediaPipe runs much faster with good lighting. You can also lower the camera resolution in the code.

---

## 📝 License

This project is open-source and free to use. Modify, distribute, and enhance it as you see fit!
#
