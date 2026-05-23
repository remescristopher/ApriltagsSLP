from djitellopy import Tello
import cv2
import numpy as np
import time

tello = Tello()

print("Connecting...")
tello.connect()

battery = tello.get_battery()

print("Battery:", battery, "%")

# Start camera
tello.streamon()

frame_read = tello.get_frame_read()

# ====================================
# TAKEOFF
# ====================================

print("Takeoff...")

tello.takeoff()

time.sleep(2)

# ====================================
# ASCEND ~40 CM
# ====================================

print("Ascending...")

start_up = time.time()

while time.time() - start_up < 1.2:

    # up-down velocity
    tello.send_rc_control(0, 0, 10, 0)

    time.sleep(0.05)

# Stop movement
tello.send_rc_control(0, 0, 0, 0)

#Baja a 25 centímetros para mejor detección
while tello.get_height() > 25:
    tello.send_rc_control(0, 0, -10, 0)
    time.sleep(0.1)
    
# ====================================
# PID HOVER FOR 20 SECONDS
# ====================================

print("Hovering for 20 seconds...")

# PID gains
Kp = 0.15
Ki = 0.0
Kd = 0.08

# PID variables
previous_error = 0
integral = 0

# Frame center
TARGET_X = 480 // 2

# Deadzone
DEADZONE = 25

hover_start = time.time()

while time.time() - hover_start < 8:

    frame = frame_read.frame

    if frame is None:
        continue

    # Resize frame
    frame = cv2.resize(frame, (480, 360))

    # Convert to grayscale
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # Blur image
    gray = cv2.GaussianBlur(gray, (9, 9), 0)

    # Detect features
    corners = cv2.goodFeaturesToTrack(
        gray,
        maxCorners=20,
        qualityLevel=0.05,
        minDistance=40
    )

    yaw_speed = 0

    if corners is not None:

        corners = np.int0(corners)

        # Obtener promedio de todos los puntos
        x_avg = int(np.mean(corners[:, 0, 0]))
        y_avg = int(np.mean(corners[:, 0, 1]))

        # Error respecto al centro
        error = x_avg - TARGET_X

        # Deadzone
        if abs(error) < DEADZONE:
            error = 0

        integral += error
        derivative = error - previous_error

        output = (
            Kp * error +
            Ki * integral +
            Kd * derivative
        )

        previous_error = error

        # Limitar velocidad
        yaw_speed = int(
            max(min(output, 4), -4)
        )

        # Dibujar puntos
        for corner in corners:
            x, y = corner.ravel()

            cv2.circle(
                frame,
                (x, y),
                3,
                (0, 255, 0),
                -1
            )

        # Dibujar punto promedio
        cv2.circle(
            frame,
            (x_avg, y_avg),
            8,
            (0, 0, 255),
            -1
        )

    # Hover estable
    tello.send_rc_control(
        0,
        0,
        0,
        yaw_speed
    )

    cv2.imshow("Hover PID", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

    time.sleep(0.05)





print("Landing...")

tello.send_rc_control(0, 0, 0, 0)

tello.land()

tello.streamoff()
cv2.destroyAllWindows()
tello.end()
print("Drone stopped")