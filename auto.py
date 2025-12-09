import mouse
import pyautogui
import time

time.sleep(2)
print("👉 You will make two clicks (ignore taskbar clicks):")
print("   1st click = Export icon")
print("   2nd click = Export Forwarded Calls option")
print("Program will stop automatically after 2 confirmed clicks.\n")

coords = []
waiting_for_confirmation = False
last_click = None

screen_width, screen_height = pyautogui.size()
TASKBAR_THRESHOLD = 50  # bottom 50 pixels will be ignored

def record_click(event):
    global waiting_for_confirmation, last_click

    if isinstance(event, mouse.ButtonEvent) and event.event_type == "down":
        x, y = pyautogui.position()
        
        # Ignore clicks in the taskbar area
        if y >= screen_height - TASKBAR_THRESHOLD:
            print(f"⬇ Ignored click at ({x}, {y}) - in taskbar area")
            return
        
        # Only consider clicks above the taskbar
        last_click = (x, y, event.button)
        waiting_for_confirmation = True
        mouse.unhook(record_click)  # temporarily stop listening
        print(f"\n📍 You clicked at: ({x}, {y}) with {event.button} button")

# Start listening
mouse.hook(record_click)

# Main loop: wait for 2 confirmed clicks
try:
    while len(coords) < 2:
        if waiting_for_confirmation and last_click:
            confirm = input("✅ Is this correct? (y/n): ").strip().lower()
            if confirm == "y":
                coords.append((last_click[0], last_click[1]))
                print(f"✔️ Confirmed: {coords[-1]}")
            else:
                print("❌ Discarded, please click again.")

            # Reset state
            waiting_for_confirmation = False
            last_click = None
            mouse.hook(record_click)  # re-enable listening

        time.sleep(0.1)

except KeyboardInterrupt:
    pass

print("\n✅ Final Confirmed Coordinates:")
if len(coords) >= 2:
    print(f"Export icon: {coords[0]}")
    print(f"Forwarded Calls: {coords[1]}")
else:
    print("Not enough confirmed clicks recorded.")
