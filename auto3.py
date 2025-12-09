import pyautogui
import mouse
import time
import subprocess
import json
import os
import pygetwindow as gw  # pip install pygetwindow

# Paths
netbeans = r"C:\Program Files\Apache NetBeans\bin\netbeans64.exe"
nps_file = r"C:\Users\Z0055DXU\OneDrive - Siemens AG\Desktop\After_65AC.nps"
csv_file = r"C:\Users\Z0055DXU\OneDrive - Siemens AG\Desktop\After_65AC.csv"

coords_file = "coords.json"

# --- Launch NetBeans ---
subprocess.Popen([netbeans, nps_file])
time.sleep(25)  # wait for NetBeans

# --- Helper to record clicks with confirmation ---
def record_clicks(num_clicks=2):
    confirmed_coords = []

    def on_click(event):
        if isinstance(event, mouse.ButtonEvent) and event.event_type == "down":
            x, y = pyautogui.position()
            if y > pyautogui.size().height - 100:
                print(f"⬇ Ignored click at ({x}, {y}) - in taskbar area")
                return
            print(f"📍 You clicked at: ({x}, {y}) with {event.button} button")
            confirm = input("✅ Is this correct? (y/n): ").lower()
            if confirm == 'y':
                confirmed_coords.append((x, y))
                print(f"✔️ Confirmed: ({x}, {y})")
            else:
                print("❌ Discarded, please click again.")
            if len(confirmed_coords) >= num_clicks:
                mouse.unhook_all()

    print(f"👉 Please click {num_clicks} target locations (ignoring taskbar clicks).")
    mouse.hook(on_click)

    while len(confirmed_coords) < num_clicks:
        time.sleep(0.1)

    return confirmed_coords

# --- Load or record coordinates ---
if os.path.exists(coords_file):
    with open(coords_file, "r") as f:
        coords = json.load(f)
    print("✅ Loaded saved coordinates.")
else:
    coords = record_clicks()
    with open(coords_file, "w") as f:
        json.dump(coords, f)
    print("✅ Saved confirmed coordinates for future runs.")

# --- Automate the clicks ---
time.sleep(2)
pyautogui.click(coords[0])  # Export icon
time.sleep(2)
pyautogui.click(coords[1])  # Export Forwarded Calls
time.sleep(2)

# --- Save as CSV ---
print("💾 Saving CSV...")

# Focus the NetBeans Save dialog window
time.sleep(1)
windows = gw.getWindowsWithTitle("Save As")  # exact dialog title
if windows:
    win = windows[0]
    win.activate()  # bring it to front
    time.sleep(0.5)

# Type filename and press Enter
pyautogui.typewrite("sample")
time.sleep(0.5)
pyautogui.press('enter')

print(f"✅ CSV exported to: {csv_file}")
