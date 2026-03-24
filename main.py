import cv2
import winsound
import tkinter as tk
from PIL import Image, ImageTk

# Load models
face_cascade = cv2.CascadeClassifier("haarcascade_frontalface_default.xml")
eye_cascade = cv2.CascadeClassifier("haarcascade_eye.xml")

# Globals
cap = None
running = False
eye_closed_frames = 0
threshold = 12
alarm_on = False

def start_camera():
    global cap, running
    cap = cv2.VideoCapture(0)
    running = True
    update_frame()

def stop_camera():
    global running, cap
    running = False
    if cap:
        cap.release()
    label.config(image='')

def update_frame():
    global eye_closed_frames, alarm_on

    if not running:
        return

    ret, frame = cap.read()
    if not ret:
        return

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.3, 5)

    status = "ACTIVE"

    for (x, y, w, h) in faces:
        cv2.rectangle(frame, (x, y), (x+w, y+h), (255, 0, 0), 2)

        roi_gray = gray[y:y + int(h/2), x:x+w]
        roi_color = frame[y:y + int(h/2), x:x+w]

        eyes = eye_cascade.detectMultiScale(roi_gray, 1.1, 8)

        if len(eyes) == 0:
            eye_closed_frames += 1
        else:
            eye_closed_frames = 0
            alarm_on = False

        for (ex, ey, ew, eh) in eyes:
            cv2.rectangle(roi_color, (ex, ey), (ex+ew, ey+eh), (0, 255, 0), 2)

    if eye_closed_frames > threshold:
        status = "DROWSY"
        if not alarm_on:
            winsound.Beep(1000, 500)
            alarm_on = True

    # Put status text
    cv2.putText(frame, status, (20, 40),
                cv2.FONT_HERSHEY_SIMPLEX, 1,
                (0, 0, 255) if status == "DROWSY" else (0, 255, 0), 3)

    # Convert frame to Tkinter format
    frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    img = Image.fromarray(frame)
    imgtk = ImageTk.PhotoImage(image=img)

    label.imgtk = imgtk
    label.configure(image=imgtk)

    # Repeat
    label.after(10, update_frame)

# GUI setup
root = tk.Tk()
root.title("Drowsiness Detector")

label = tk.Label(root)
label.pack()

btn_start = tk.Button(root, text="Start", command=start_camera)
btn_start.pack(side=tk.LEFT, padx=10, pady=10)

btn_stop = tk.Button(root, text="Stop", command=stop_camera)
btn_stop.pack(side=tk.RIGHT, padx=10, pady=10)

root.mainloop()