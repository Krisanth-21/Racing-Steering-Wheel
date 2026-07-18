import cv2
import mediapipe as mp
import numpy as np
import math
import time
import platform
from pynput.keyboard import Key, Controller

CAMERA_INDEX       = 0
DEAD_ZONE_DEG      = 12
RELEASE_ZONE_DEG   = 6
SOFT_ZONE_DEG      = 25
FLIP_CAMERA        = True
SHOW_ANGLE         = True
MIN_DETECTION_CONF = 0.7
MIN_TRACKING_CONF  = 0.5
GRACE_FRAMES       = 8

CLR_WHEEL   = (255, 220, 0)
CLR_LEFT    = (255, 0, 255)
CLR_RIGHT   = (0, 255, 128)
CLR_NEUTRAL = (255, 220, 0)
CLR_TEXT    = (255, 255, 255)
CLR_ACCENT  = (255, 160, 0)
CLR_HAND_L  = (255, 0, 255)
CLR_HAND_R  = (0, 255, 128)
CLR_WARNING = (0, 140, 255)

keyboard   = Controller()
mp_hands   = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils


def draw_bracket(img, pt, size=14, color=(255, 220, 0), thickness=2):
    x, y = pt
    cv2.line(img, (x - size, y - size), (x - size + 6, y - size), color, thickness)
    cv2.line(img, (x - size, y - size), (x - size, y - size + 6), color, thickness)
    cv2.line(img, (x + size, y - size), (x + size - 6, y - size), color, thickness)
    cv2.line(img, (x + size, y - size), (x + size, y - size + 6), color, thickness)
    cv2.line(img, (x - size, y + size), (x - size + 6, y + size), color, thickness)
    cv2.line(img, (x - size, y + size), (x - size, y + size - 6), color, thickness)
    cv2.line(img, (x + size, y + size), (x + size - 6, y + size), color, thickness)
    cv2.line(img, (x + size, y + size), (x + size, y + size - 6), color, thickness)


def draw_dashed_line(img, pt1, pt2, color, thickness=1, dash_len=8, space_len=6):
    dist = math.hypot(pt2[0] - pt1[0], pt2[1] - pt1[1])
    if dist == 0:
        return
    dx = (pt2[0] - pt1[0]) / dist
    dy = (pt2[1] - pt1[1]) / dist
    curr = 0
    while curr < dist:
        x1 = int(pt1[0] + dx * curr)
        y1 = int(pt1[1] + dy * curr)
        x2 = int(pt1[0] + dx * min(curr + dash_len, dist))
        y2 = int(pt1[1] + dy * min(curr + dash_len, dist))
        cv2.line(img, (x1, y1), (x2, y2), color, thickness)
        curr += dash_len + space_len


def draw_panel(img, pt1, pt2, color, thickness=1, chamfer=15, alpha=0.65):
    x1, y1 = pt1
    x2, y2 = pt2
    pts = np.array([
        [x1 + chamfer, y1],
        [x2 - chamfer, y1],
        [x2, y1 + chamfer],
        [x2, y2 - chamfer],
        [x2 - chamfer, y2],
        [x1 + chamfer, y2],
        [x1, y2 - chamfer],
        [x1, y1 + chamfer]
    ], np.int32)
    overlay = img.copy()
    cv2.fillPoly(overlay, [pts], (15, 12, 10))
    cv2.addWeighted(overlay, alpha, img, 1 - alpha, 0, img)
    cv2.polylines(img, [pts], True, color, thickness)


class SteeringController:
    def __init__(self):
        self.keys_held     = {Key.left: False, Key.right: False, Key.up: False}
        self.angle_history = []
        self.HISTORY_LEN   = 1

    def _press(self, key):
        if not self.keys_held[key]:
            keyboard.press(key)
            self.keys_held[key] = True

    def _release(self, key):
        if self.keys_held[key]:
            keyboard.release(key)
            self.keys_held[key] = False

    def release_all(self):
        for key in list(self.keys_held.keys()):
            try:
                keyboard.release(key)
            except Exception:
                pass
            self.keys_held[key] = False
        self.angle_history.clear()

    def smooth_angle(self, raw_angle: float) -> float:
        self.angle_history.append(raw_angle)
        if len(self.angle_history) > self.HISTORY_LEN:
            self.angle_history.pop(0)
        return float(np.mean(self.angle_history))

    def update(self, left_wrist, right_wrist):
        dx = right_wrist[0] - left_wrist[0]
        dy = right_wrist[1] - left_wrist[1]

        raw_angle_rad = math.atan2(dy, dx)
        raw_angle_deg = math.degrees(raw_angle_rad)
        angle = self.smooth_angle(raw_angle_deg)

        direction = "STRAIGHT"
        if angle < -DEAD_ZONE_DEG:
            direction = "LEFT"
        elif angle > DEAD_ZONE_DEG:
            direction = "RIGHT"
        elif self.keys_held[Key.left] and angle > -RELEASE_ZONE_DEG:
            direction = "STRAIGHT"
        elif self.keys_held[Key.right] and angle < RELEASE_ZONE_DEG:
            direction = "STRAIGHT"

        strength = 0.0
        if direction == "LEFT":
            strength = min(1.0, (abs(angle) - DEAD_ZONE_DEG) / (SOFT_ZONE_DEG - DEAD_ZONE_DEG))
            self._press(Key.left)
            self._release(Key.right)
        elif direction == "RIGHT":
            strength = min(1.0, (abs(angle) - DEAD_ZONE_DEG) / (SOFT_ZONE_DEG - DEAD_ZONE_DEG))
            self._press(Key.right)
            self._release(Key.left)
        else:
            self._release(Key.left)
            self._release(Key.right)

        return angle, direction, strength


def draw_steering_wheel(frame, center, angle_deg, direction, strength):
    h, w = frame.shape[:2]
    radius = int(min(w, h) * 0.11)
    cx, cy = center

    overlay = frame.copy()
    cv2.circle(overlay, center, radius + 10, (10, 10, 15), -1)
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

    color = CLR_NEUTRAL
    if direction == "LEFT":
        color = CLR_LEFT
    elif direction == "RIGHT":
        color = CLR_RIGHT

    for i in range(0, 360, 15):
        rad = math.radians(i)
        inner_r = radius + 4
        outer_r = radius + 9 if i % 45 == 0 else radius + 6
        x1 = int(cx + inner_r * math.cos(rad))
        y1 = int(cy + inner_r * math.sin(rad))
        x2 = int(cx + outer_r * math.cos(rad))
        y2 = int(cy + outer_r * math.sin(rad))
        cv2.line(frame, (x1, y1), (x2, y2), CLR_ACCENT, 1)

    overlay = frame.copy()
    cv2.circle(overlay, (cx, cy), radius, color, 4)
    cv2.addWeighted(overlay, 0.35, frame, 0.65, 0, frame)
    cv2.circle(frame, (cx, cy), radius, (255, 255, 255), 1)

    for sa in [0, 120, 240]:
        rad = math.radians(sa - angle_deg)
        x1 = int(cx + radius * 0.2 * math.cos(rad))
        y1 = int(cy - radius * 0.2 * math.sin(rad))
        x2 = int(cx + radius * 0.95 * math.cos(rad))
        y2 = int(cy - radius * 0.95 * math.sin(rad))
        overlay = frame.copy()
        cv2.line(overlay, (x1, y1), (x2, y2), color, 3)
        cv2.addWeighted(overlay, 0.4, frame, 0.6, 0, frame)
        cv2.line(frame, (x1, y1), (x2, y2), (255, 255, 255), 1)

    if angle_deg != 0:
        angle_draw = int(angle_deg)
        cv2.ellipse(frame, (cx, cy), (radius + 5, radius + 5), 0, 270, 270 + angle_draw, color, 3)

    cv2.circle(frame, (cx, cy), 12, (15, 12, 10), -1)
    cv2.circle(frame, (cx, cy), 12, color, 1)
    cv2.circle(frame, (cx, cy), 4, color, -1)


def draw_hud(frame, angle, direction, strength, both_hands_visible, fps):
    h, w = frame.shape[:2]
    font = cv2.FONT_HERSHEY_SIMPLEX

    if not both_hands_visible:
        overlay = frame.copy()
        cv2.rectangle(overlay, (0, 0), (w, 40), (0, 70, 120), -1)
        cv2.addWeighted(overlay, 0.55, frame, 0.45, 0, frame)
        cv2.putText(frame, "STATUS: TARGET ACQUISITION LOST - SHOW BOTH HANDS", (20, 26), font, 0.55, CLR_WARNING, 2)

    draw_panel(frame, (20, h - 135), (w - 20, h - 15), CLR_ACCENT, thickness=1, chamfer=15, alpha=0.65)
    bar_w = int(w * 0.42)
    bar_h = 10
    bar_x = (w - bar_w) // 2
    bar_y = h - 90
    mid = bar_x + bar_w // 2
    cv2.line(frame, (mid, bar_y - 8), (mid, bar_y + bar_h + 8), CLR_ACCENT, 2)
    num_segments = 10
    segment_spacing = 3
    total_gaps = num_segments - 1
    total_active_w = (bar_w // 2) - 15
    seg_w = (total_active_w - (total_gaps * segment_spacing)) // num_segments
    for i in range(num_segments):
        seg_x1 = mid - 10 - (i * (seg_w + segment_spacing)) - seg_w
        seg_x2 = seg_x1 + seg_w
        active_threshold = (i + 1) / num_segments
        if direction == "LEFT" and strength >= active_threshold:
            cv2.rectangle(frame, (seg_x1, bar_y), (seg_x2, bar_y + bar_h), CLR_LEFT, -1)
        else:
            cv2.rectangle(frame, (seg_x1, bar_y), (seg_x2, bar_y + bar_h), (40, 40, 45), -1)

    for i in range(num_segments):
        seg_x1 = mid + 10 + (i * (seg_w + segment_spacing))
        seg_x2 = seg_x1 + seg_w
        active_threshold = (i + 1) / num_segments
        if direction == "RIGHT" and strength >= active_threshold:
            cv2.rectangle(frame, (seg_x1, bar_y), (seg_x2, bar_y + bar_h), CLR_RIGHT, -1)
        else:
            cv2.rectangle(frame, (seg_x1, bar_y), (seg_x2, bar_y + bar_h), (40, 40, 45), -1)

    cv2.putText(frame, "STEER L", (bar_x + 10, bar_y - 12), font, 0.45, CLR_LEFT if direction == "LEFT" else CLR_TEXT, 1)
    cv2.putText(frame, "STEER R", (bar_x + bar_w - 75, bar_y - 12), font, 0.45, CLR_RIGHT if direction == "RIGHT" else CLR_TEXT, 1)

    dir_color = CLR_LEFT if direction == "LEFT" else (CLR_RIGHT if direction == "RIGHT" else CLR_NEUTRAL)
    if direction == "STRAIGHT":
        hud_text = "[ INPUT: NEUTRAL ]"
    else:
        hud_text = f"[ INPUT: {direction} ({int(strength*100)}%) ]"
    cv2.putText(frame, hud_text, (mid - 110, bar_y + bar_h + 30), font, 0.65, dir_color, 2)

    status_label = "ONLINE" if both_hands_visible else "WAITING"
    status_color = CLR_RIGHT if both_hands_visible else CLR_WARNING
    cv2.putText(frame, f"STATUS : {status_label}", (35, h - 105), font, 0.45, status_color, 1)
    cv2.putText(frame, f"ANGLE  : {angle:+.1f} deg", (35, h - 75), font, 0.45, CLR_TEXT, 1)
    cv2.putText(frame, f"LIMITS : {DEAD_ZONE_DEG}d - {SOFT_ZONE_DEG}d", (35, h - 45), font, 0.4, (180, 180, 180), 1)

    active_inputs = []
    if direction == "LEFT": active_inputs.append("LEFT_KEY")
    if direction == "RIGHT": active_inputs.append("RIGHT_KEY")
    active_keys_str = ", ".join(active_inputs) if active_inputs else "NONE"

    cv2.putText(frame, f"ENGINE : {fps:.0f} FPS", (w - 230, h - 105), font, 0.45, CLR_ACCENT, 1)
    cv2.putText(frame, f"OUTPUT : {active_keys_str}", (w - 230, h - 75), font, 0.45, CLR_TEXT, 1)
    cv2.putText(frame, f"DRV.SYS: DIRECTSHOW", (w - 230, h - 45), font, 0.4, (180, 180, 180), 1)

    radius = int(min(w, h) * 0.11)
    draw_steering_wheel(frame, (mid, bar_y - radius - 15), angle, direction, strength)


def draw_hand_connection(frame, lw, rw):
    lx, ly = lw
    rx, ry = rw
    overlay = frame.copy()
    draw_dashed_line(overlay, (lx, ly), (rx, ry), CLR_ACCENT, thickness=6, dash_len=12, space_len=8)
    cv2.addWeighted(overlay, 0.4, frame, 0.6, 0, frame)
    draw_dashed_line(frame, (lx, ly), (rx, ry), (255, 255, 255), thickness=1, dash_len=12, space_len=8)
    draw_bracket(frame, (lx, ly), size=14, color=CLR_HAND_L, thickness=2)
    draw_bracket(frame, (rx, ry), size=14, color=CLR_HAND_R, thickness=2)
    cv2.circle(frame, (lx, ly), 6, CLR_HAND_L, -1)
    cv2.circle(frame, (rx, ry), 6, CLR_HAND_R, -1)
    mx = (lx + rx) // 2
    my = (ly + ry) // 2
    cv2.circle(frame, (mx, my), 8, CLR_WHEEL, 2)
    cv2.circle(frame, (mx, my), 3, (255, 255, 255), -1)


def main():
    backend = cv2.CAP_AVFOUNDATION if platform.system() == "Darwin" else cv2.CAP_ANY
    cap = cv2.VideoCapture(CAMERA_INDEX, backend)
    if not cap.isOpened():
        cap = cv2.VideoCapture(CAMERA_INDEX)
    if not cap.isOpened():
        print("[ERROR] Cannot open camera.")
        print("  -> On macOS: System Settings > Privacy & Security > Camera")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH,  640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    cap.set(cv2.CAP_PROP_FPS, 60)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    controller = SteeringController()

    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=2,
        model_complexity=0,
        min_detection_confidence=MIN_DETECTION_CONF,
        min_tracking_confidence=MIN_TRACKING_CONF,
    )

    conn_style     = mp_drawing.DrawingSpec(color=(80, 80, 100), thickness=1)
    landmark_style = mp_drawing.DrawingSpec(color=(200, 200, 255), thickness=1, circle_radius=2)

    prev_time    = time.time()
    angle        = 0.0
    direction    = "STRAIGHT"
    strength     = 0.0
    lost_frames  = 0

    print("=" * 50)
    print("  Virtual Steering Wheel  |  Press Q to quit")
    print("=" * 50)

    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                time.sleep(0.01)
                continue

            if FLIP_CAMERA:
                frame = cv2.flip(frame, 1)

            h, w = frame.shape[:2]

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            results = hands.process(rgb)
            rgb.flags.writeable = True

            both_visible = False

            if results.multi_hand_landmarks and results.multi_handedness:
                hand_data = {}

                for hand_landmarks, handedness in zip(results.multi_hand_landmarks, results.multi_handedness):
                    label = handedness.classification[0].label

                    mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS, landmark_style, conn_style)

                    wrist = hand_landmarks.landmark[0]
                    wx    = int(wrist.x * w)
                    wy    = int(wrist.y * h)
                    hand_data[label] = (wrist.x, wrist.y, wx, wy)

                if "Left" in hand_data and "Right" in hand_data:
                    both_visible = True
                    lost_frames  = 0
                    lx_n, ly_n, lx_px, ly_px = hand_data["Left"]
                    rx_n, ry_n, rx_px, ry_px = hand_data["Right"]

                    draw_hand_connection(frame, (lx_px, ly_px), (rx_px, ry_px))
                    angle, direction, strength = controller.update((lx_n, ly_n), (rx_n, ry_n))
                else:
                    lost_frames += 1
                    if lost_frames >= GRACE_FRAMES:
                        controller.release_all()
                        angle, direction, strength = 0.0, "STRAIGHT", 0.0
            else:
                lost_frames += 1
                if lost_frames >= GRACE_FRAMES:
                    controller.release_all()
                    angle, direction, strength = 0.0, "STRAIGHT", 0.0

            now       = time.time()
            fps       = 1.0 / max(now - prev_time, 1e-6)
            prev_time = now

            draw_hud(frame, angle, direction, strength, both_visible, fps)
            cv2.imshow("Virtual Steering Wheel", frame)

            key = cv2.waitKey(1) & 0xFF
            if key in (ord('q'), ord('Q'), 27):
                break

    finally:
        controller.release_all()
        hands.close()
        cap.release()
        cv2.destroyAllWindows()
        print("\n[INFO] Stopped. All keys released.")


if __name__ == "__main__":
    main()
