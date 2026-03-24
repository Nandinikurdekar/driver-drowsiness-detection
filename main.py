import cv2
import winsound
import tkinter as tk
from tkinter import messagebox
from PIL import Image, ImageTk
import time
import datetime
import os

# Load models
face_cascade = cv2.CascadeClassifier("haarcascade_frontalface_default.xml")
eye_cascade = cv2.CascadeClassifier("haarcascade_eye.xml")

# Globals
cap = None
running = False

eye_closed_start = None
blink_count = 0
last_blink_time = time.time()
blink_rate = 0

alarm_on = False
saved_frames = []  # NEW (store frames temporarily)

# Create folder
if not os.path.exists("screenshots"):
    os.makedirs("screenshots")

def log_event(message):
    with open("log.txt", "a") as f:
        f.write(f"{datetime.datetime.now()} - {message}\n")

def start_camera():
    global cap, running
    cap = cv2.VideoCapture(0)
    running = True
    update_frame()

def stop_camera():
    global running, cap, saved_frames

    running = False
    if cap:
        cap.release()

    label.config(image='')

    # Ask user ONLY when stopping
    if len(saved_frames) > 0:
        response = messagebox.askyesno(
            "Save Screenshots",
            "Do you want to save captured drowsiness screenshots?"
        )

        if response:
            for i, frame in enumerate(saved_frames):
                filename = f"screenshots/drowsy_{int(time.time())}_{i}.jpg"
                cv2.imwrite(filename, frame)
            log_event("Screenshots saved by user")
        else:
            log_event("Screenshots discarded by user")

    saved_frames.clear()

def update_frame():
    global eye_closed_start, blink_count, last_blink_time, blink_rate, alarm_on, saved_frames

    if not running:
        return

    ret, frame = cap.read()
    if not ret:
        return

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)

    status = "ACTIVE"
    current_time = time.time()

    for (x, y, w, h) in faces:
        cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)

        roi_gray = gray[y:y + int(h/2), x:x+w]
        roi_color = frame[y:y + int(h/2), x:x+w]

        eyes = eye_cascade.detectMultiScale(roi_gray, 1.1, 8)

        # Blink + eye closure logic
        if len(eyes) == 0:
            if eye_closed_start is None:
                eye_closed_start = current_time
        else:
            if eye_closed_start is not None:
                blink_count += 1
                eye_closed_start = None
            alarm_on = False

        # Draw eyes
        for (ex, ey, ew, eh) in eyes:
            cv2.rectangle(roi_color, (ex, ey), (ex+ew, ey+eh), (0, 255, 0), 2)

    # Blink rate per minute
    if current_time - last_blink_time >= 60:
        blink_rate = blink_count
        blink_count = 0
        last_blink_time = current_time

    # Time-based drowsiness detection
    if eye_closed_start is not None:
        duration = current_time - eye_closed_start

        cv2.putText(frame, f"Closed: {duration:.2f}s", (20, 140),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

        if duration > 2:
            status = "DROWSY"

            if not alarm_on:
                winsound.Beep(1000, 500)

                # ONLY change: store frame instead of saving immediately
                saved_frames.append(frame.copy())

                log_event("Drowsy detected (frame stored temporarily)")
                alarm_on = True

    # Display blink rate
    cv2.putText(frame, f"Blinks/min: {blink_rate}", (20, 100),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 0), 2)

    # Display status
    cv2.putText(frame, status, (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1,
                (0, 0, 255) if status == "DROWSY" else (0, 255, 0), 3)

    # Convert to Tkinter format
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    img = Image.fromarray(frame)
    imgtk = ImageTk.PhotoImage(image=img)

    label.imgtk = imgtk
    label.configure(image=imgtk)

    label.after(10, update_frame)

# GUI
root = tk.Tk()
root.title("Drowsiness Detection System")

label = tk.Label(root)
label.pack()

btn_start = tk.Button(root, text="Start", command=start_camera)
btn_start.pack(side=tk.LEFT, padx=10, pady=10)

btn_stop = tk.Button(root, text="Stop", command=stop_camera)
btn_stop.pack(side=tk.RIGHT, padx=10, pady=10)

root.mainloop()