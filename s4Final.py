import cv2
import socket
import numpy as np
from ultralytics import YOLO

# ─── UDP Setup ───────────────────────────────────────────────────────────────
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp_host = '0.0.0.0'
udp_port = 12345
sock.bind((udp_host, udp_port))

# Config 
# ──────────────────────
url = "http://172.20.10.2:8080/video"  # IP camera or webcam URL
#url = 0
ROBOT_IP = '172.20.10.5'
ROBOT_PORT = 12345

TARGET_CLASS = 'TennisBall'            # Class name in your best.pt model
CONFIDENCE_THRESHOLD = 0.5             # Minimum detection confidence

robot_speed = 150;

# ---> NEW: Proximity Stop Setting <---
# If the ball's bounding box is wider than this many pixels, the robot stops.
# You can increase or decrease this number to change how close it gets!
close_proximity_width = 250

# Trail buffer for visualizing ball movement
trail_buffer = []

# ==============================================================================
# --- Config for Visual Control Zones ---
# ==============================================================================
v_left_line_fraction = 0.35  
v_right_line_fraction = 0.65 
h_stop_line_fraction = 0.70 

left_line_color = (0, 255, 0) 
right_line_color = (255, 0, 255) 
rect_target_color = (0, 0, 255) 
stop_line_color = (255, 0, 0) 
control_line_thickness = 3
font_scale = 1.0
font_thickness = 2
# ==============================================================================

# ─── Load YOLOv8 Model ───────────────────────────────────────────────────────
print(" model laoding in the background..")
#model = YOLO('best copy.pt')
model = YOLO('best copy.pt')
print("Model loaded successfully!")
print(f"Model classes: {model.names}")


def detect_tennis_ball(frame):
    results = model(frame, verbose=False)[0]

    best_box = None
    best_conf = 0.0

    for box in results.boxes:
        cls_id = int(box.cls[0])
        cls_name = model.names[cls_id].lower()
        conf = float(box.conf[0])

        if TARGET_CLASS.lower() in cls_name and conf > CONFIDENCE_THRESHOLD:
            if conf > best_conf:
                best_conf = conf
                best_box = box

    if best_box is not None:
        x1, y1, x2, y2 = map(int, best_box.xyxy[0])
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2
        return cx, cy, (x1, y1, x2, y2), best_conf

    return None, None, None, None


def show_live_camera_feed():
    global robot_speed, trail_buffer

    cap = cv2.VideoCapture(url)

    if not cap.isOpened():
        print("Error: Could not open camera.")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    cv2.namedWindow('Ball Chasing', cv2.WINDOW_NORMAL)
    cv2.resizeWindow('Ball Chasing', 1280, 720)

    while True:
        ret, frame = cap.read()
        frame=cv2.flip(frame,1)
        if not ret:
            print("Error: Failed to capture frame.")
            break

        frame_h, frame_w = frame.shape[:2]
        
        v_boundary_left_x = int(frame_w * v_left_line_fraction)
        v_boundary_right_x = int(frame_w * v_right_line_fraction)
        h_stop_line_y = int(frame_h * h_stop_line_fraction)

        # ── Detection ────────────────────────────────────────────────────────
        ball_x, ball_y, bbox, conf = detect_tennis_ball(frame)

        # ── Visualization ────────────────────────────────────────────────────
        if ball_x is not None:
            x1, y1, x2, y2 = bbox

            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
            cv2.circle(frame, (ball_x, ball_y), 6, (0, 255, 0), -1)

            label = f"Tennis Ball {conf:.2f}"
            cv2.putText(frame, label, (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

            cv2.putText(frame, f"X: {ball_x}, Y: {ball_y}",
                        (x1, y2 + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

            if len(trail_buffer) >= 10:
                trail_buffer.pop(0)
            trail_buffer.append((ball_x, ball_y))

            for i in range(1, len(trail_buffer)):
                if trail_buffer[i - 1] and trail_buffer[i]:
                    cv2.line(frame, trail_buffer[i - 1], trail_buffer[i], (0, 200, 255), 2)
        else:
            trail_buffer.clear()

        # ── Draw Control Zone Boundaries and Labels ──────────────────────────
        cv2.line(frame, (v_boundary_left_x, 0), (v_boundary_left_x, frame_h), 
                 left_line_color, control_line_thickness)
        cv2.line(frame, (v_boundary_right_x, 0), (v_boundary_right_x, frame_h), 
                 right_line_color, control_line_thickness)
        cv2.line(frame, (v_boundary_left_x, h_stop_line_y), 
                 (v_boundary_right_x, h_stop_line_y), 
                 stop_line_color, control_line_thickness)
        
        font = cv2.FONT_HERSHEY_SIMPLEX
        cv2.putText(frame, "Left", (v_boundary_left_x // 2, frame_h // 2), 
                    font, font_scale, left_line_color, font_thickness)
        cv2.putText(frame, "Right", ((v_boundary_right_x + frame_w) // 2, frame_h // 2), 
                    font, font_scale, right_line_color, font_thickness)
        cv2.putText(frame, "Forward", (v_boundary_left_x + 10, h_stop_line_y - 20), 
                    font, font_scale, rect_target_color, font_thickness)
        cv2.putText(frame, "Stop", (v_boundary_left_x + 10, (h_stop_line_y + frame_h) // 2), 
                    font, font_scale, stop_line_color, font_thickness)
        
        # coord_text = f"X: {v_boundary_left_x}, Y: {h_stop_line_y}, Z: {v_boundary_right_x}"
        # cv2.putText(frame, coord_text, ((frame_w // 2) - 130, frame_h - 22), 
        #             font, font_scale - 0.2, (0, 0, 0), font_thickness + 2) 
        # cv2.putText(frame, coord_text, ((frame_w // 2) - 132, frame_h - 20), 
        #             font, font_scale - 0.2, (0, 255, 255), font_thickness) 

        # ==============================================================================
        # --- NEW: Updated Robot Command Logic with Proximity Stop ---
        # ==============================================================================
        
        if ball_x is not None and ball_y is not None:
            # Calculate how wide the ball is on the screen
            x1, y1, x2, y2 = bbox
            ball_width = x2 - x1
            
            # 1. EMERGENCY STOP CHECK: Is the ball super close?
            if ball_width > close_proximity_width:
                robot_command = "s,0"
                # Optional: print a message so you know why it stopped!
                cv2.putText(frame, " Near", (frame_w // 2 - 100, 100), 
                            cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 3)
            
            # 2. NORMAL NAVIGATION CHECK
            else:
                if ball_x < v_boundary_left_x:
                    robot_command = f"l,{robot_speed + 30}" 
                elif ball_x > v_boundary_right_x:
                    robot_command = f"r,{robot_speed + 30}" 
                else:
                    if ball_y < h_stop_line_y:
                        robot_command = f"f,{robot_speed}"
                    else:
                        robot_command = "s,0"
        else:
            robot_command = "s,0" 
        # ==============================================================================

        # ── Display Command ───────────────────────────────────────────────────
        print("Robot Command:", robot_command)
        cv2.putText(frame, "Robot Command: " + robot_command, (12, 32),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4) 
        cv2.putText(frame, "Robot Command: " + robot_command, (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2) 

        cv2.imshow('Ball Chasing', frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

        sock.sendto(robot_command.encode("utf-8"), (ROBOT_IP, ROBOT_PORT))

    cap.release()
    cv2.destroyAllWindows()

# ─── Entry Point ──────────────────────────────────────────────────────────────
show_live_camera_feed()