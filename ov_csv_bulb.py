# EEG Alpha Wave Control Simulation with MANUAL CONTROL - SIMPLIFIED VERSION
# Press 'A' to simulate alpha waves, 'Space' to toggle bulb manually

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from scipy import signal
import tkinter as tk
from tkinter import ttk
import time
from scipy.integrate import trapezoid  # Fixed the deprecation warning

# ==================== SIMULATION PARAMETERS ====================
fs = 250
duration = 30.0
update_interval = 100
window_size = 5

# ==================== MANUAL CONTROL SETTINGS ====================
manual_alpha_active = False
manual_alpha_duration = 2.0
manual_alpha_end_time = 0
manual_alpha_power = 80.0

# ==================== DATA BUFFER ====================
min_samples_for_analysis = 512
eeg_buffer = np.array([])
buffer_max_size = fs * 10

# ==================== SETUP PLOTTING ENVIRONMENT ====================
fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8))
fig.suptitle('EEG Alpha Wave Control Simulation - PRESS A FOR ALPHA, SPACE FOR MANUAL TOGGLE', 
             fontsize=14, fontweight='bold', color='darkblue')

# Plot 1: Synthetic EEG signal display
x = np.arange(0, window_size, 1/fs)
line, = ax1.plot(x, np.zeros_like(x), 'b-', linewidth=1.5, label='EEG Signal')
ax1.set_ylabel('Amplitude (µV)', fontweight='bold')
ax1.set_title('Synthetic EEG Signal (Occipital Channel O1)', fontweight='bold')
ax1.set_ylim(-50, 50)
ax1.grid(True, alpha=0.3)
ax1.legend()

# Plot 2: Alpha power over time
power_x = np.arange(0, duration, 0.1)
alpha_power = np.zeros_like(power_x)
power_line, = ax2.plot(power_x, alpha_power, 'g-', linewidth=2, label='Alpha Power')
ax2.set_xlabel('Time (s)', fontweight='bold')
ax2.set_ylabel('Alpha Power (µV²/Hz)', fontweight='bold')
ax2.set_title('Alpha Band (8-12 Hz) Power - Control Signal', fontweight='bold')
ax2.set_ylim(0, 150)
ax2.grid(True, alpha=0.3)

# Add threshold line
threshold = 40
threshold_line = ax2.axhline(y=threshold, color='r', linestyle='--', 
                            linewidth=2, label=f'Control Threshold ({threshold})')
ax2.legend()

# Manual control text indicator only (simpler approach)
manual_text = ax2.text(0.5, 130, "", fontsize=12, color='orange', ha='center', 
                      weight='bold', visible=False, backgroundcolor='yellow', alpha=0.7)

# ==================== VIRTUAL LIGHT BULB INTERFACE ====================
root = tk.Tk()
root.title("Alpha Wave Appliance Control")
root.geometry("400x320")

# Control instructions
instruction_label = ttk.Label(root, 
    text="Controls: A = Alpha Waves | Space = Manual Toggle | R = Reset",
    font=("Arial", 10), foreground="darkgreen")
instruction_label.pack(pady=5)

canvas = tk.Canvas(root, width=200, height=150, bg='white')
canvas.pack(pady=5)

# Draw the light bulb
bulb = canvas.create_oval(50, 20, 150, 120, fill="grey", outline="black", width=2)
canvas.create_rectangle(80, 120, 120, 140, fill="silver", outline="black", width=1)

status_label = ttk.Label(root, text="State: IDLE | Bulb: OFF", 
                        font=("Arial", 12), foreground="blue")
status_label.pack(pady=2)

power_label = ttk.Label(root, text="Current Alpha Power: 0.0", 
                       font=("Arial", 10))
power_label.pack(pady=1)

buffer_label = ttk.Label(root, text="Buffer: 0/512 samples", 
                        font=("Arial", 9), foreground="gray")
buffer_label.pack(pady=1)

manual_label = ttk.Label(root, text="Manual Control: INACTIVE", 
                        font=("Arial", 10), foreground="red")
manual_label.pack(pady=2)

# Add control buttons for easier testing
button_frame = ttk.Frame(root)
button_frame.pack(pady=5)

def activate_alpha():
    global manual_alpha_active, manual_alpha_end_time
    manual_alpha_active = True
    manual_alpha_end_time = current_time + manual_alpha_duration
    manual_label.config(text="Manual Control: ACTIVE (Alpha Waves)", foreground="green")
    manual_text.set_text("MANUAL ALPHA ACTIVE")
    manual_text.set_visible(True)
    print("Manual alpha waves activated!")

def manual_toggle():
    global bulb_on
    bulb_on = not bulb_on
    update_bulb_display("MANUAL", manual_alpha_power, len(eeg_buffer))
    print(f"Manual toggle! Bulb now: {'ON' if bulb_on else 'OFF'}")

def reset_control():
    global manual_alpha_active
    manual_alpha_active = False
    manual_text.set_visible(False)
    manual_label.config(text="Manual Control: INACTIVE", foreground="red")
    print("Manual control reset!")

alpha_btn = ttk.Button(button_frame, text="Alpha Waves (A)", command=activate_alpha)
alpha_btn.pack(side=tk.LEFT, padx=5)

toggle_btn = ttk.Button(button_frame, text="Toggle Bulb (Space)", command=manual_toggle)
toggle_btn.pack(side=tk.LEFT, padx=5)

reset_btn = ttk.Button(button_frame, text="Reset (R)", command=reset_control)
reset_btn.pack(side=tk.LEFT, padx=5)

# ==================== CONTROL SYSTEM STATE VARIABLES ====================
bulb_on = False
state = "IDLE"
hold_start_time = 0
refractory_end = 0
current_time = 0
last_update_time = time.time()

# ==================== KEYBOARD CONTROL FUNCTIONS ====================
def on_key_press(event):
    """Handle keyboard presses for manual control"""
    if event.key == 'a':  # Press 'A' for alpha waves
        activate_alpha()
    elif event.key == ' ':  # Press SPACE for manual toggle
        manual_toggle()
    elif event.key == 'r':  # Press 'R' to reset
        reset_control()

# Connect the keyboard handler
fig.canvas.mpl_connect('key_press_event', on_key_press)

# ==================== HELPER FUNCTIONS ====================
def update_bulb_display(new_state, current_power, buffer_size):
    colors = {
        "IDLE": "grey", "RISING": "lightyellow", "TRIGGERED": "orange",
        "ON": "yellow", "REFractORY": "lightgrey", "BUFFERING": "blue",
        "MANUAL": "purple"
    }
    
    status_texts = {
        "IDLE": f"State: IDLE | Bulb: {'ON' if bulb_on else 'OFF'}",
        "RISING": "State: DETECTING ALPHA...",
        "TRIGGERED": "State: TRIGGERED! TOGGLING...",
        "ON": f"State: STABLE | Bulb: {'ON' if bulb_on else 'OFF'}",
        "REFractORY": "State: REFRACTORY (Cool-down)",
        "BUFFERING": "State: BUFFERING DATA...",
        "MANUAL": f"State: MANUAL CONTROL | Bulb: {'ON' if bulb_on else 'OFF'}"
    }
    
    canvas.itemconfig(bulb, fill=colors.get(new_state, "grey"))
    status_label.config(text=status_texts.get(new_state, "State: UNKNOWN"))
    power_label.config(text=f"Current Alpha Power: {current_power:.1f}")
    buffer_label.config(text=f"Buffer: {buffer_size}/512 samples")

def generate_synthetic_eeg(time_points):
    """Generate EEG data with optional manual alpha"""
    global manual_alpha_active, manual_alpha_power
    
    # Base background noise
    noise = np.random.normal(0, 3, len(time_points))
    
    # Eye blink artifacts
    blink_probability = 0.001
    blink_mask = np.random.random(len(time_points)) < blink_probability
    blinks = blink_mask * np.random.uniform(20, 50, len(time_points))
    
    # Automatic alpha waves (every 5 seconds)
    auto_alpha_present = (int(time_points[-1]) % 5 < 2) if len(time_points) > 0 else False
    
    # Manual alpha waves (override automatic)
    if manual_alpha_active and current_time < manual_alpha_end_time:
        # Strong, clean manual alpha
        alpha_waves = manual_alpha_power/3 * np.sin(2 * np.pi * 10 * time_points)
    elif auto_alpha_present:
        # Automatic alpha with variability
        base_freq = 10
        freq_variability = 1.5
        actual_freq = base_freq + np.random.normal(0, freq_variability)
        amplitude = 25 * (1 + 0.3 * np.sin(2 * np.pi * 0.5 * time_points))
        alpha_waves = amplitude * np.sin(2 * np.pi * actual_freq * time_points)
    else:
        alpha_waves = np.zeros_like(time_points)
    
    return noise + blinks + alpha_waves

def calculate_alpha_power(eeg_data, sampling_rate):
    """Calculate power in the alpha band"""
    if len(eeg_data) < 64:
        return 0
    
    nperseg = min(256, len(eeg_data))
    noverlap = min(128, nperseg - 1)
    
    try:
        frequencies, power_spectrum = signal.welch(eeg_data, sampling_rate, 
                                                  nperseg=nperseg,
                                                  noverlap=noverlap)
        
        alpha_band = (frequencies >= 8) & (frequencies <= 12)
        
        if np.any(alpha_band):
            # Use trapezoid instead of trapz to fix deprecation warning
            return trapezoid(power_spectrum[alpha_band], frequencies[alpha_band])
        else:
            return 0
    except:
        return 0

# ==================== MAIN ANIMATION UPDATE FUNCTION ====================
def update_animation_frame(frame):
    global current_time, state, hold_start_time, refractory_end, bulb_on, eeg_buffer
    global last_update_time, manual_alpha_active
    
    current_time = time.time() - last_update_time
    
    # Check if manual alpha should end
    if manual_alpha_active and current_time >= manual_alpha_end_time:
        manual_alpha_active = False
        manual_text.set_visible(False)
        manual_label.config(text="Manual Control: INACTIVE", foreground="red")
    
    # Update manual text position to follow time
    if manual_alpha_active:
        manual_text.set_position((current_time, 130))
        manual_text.set_visible(True)
    
    # Generate new EEG data
    samples_to_generate = int(fs * update_interval / 1000)
    new_time_points = np.linspace(current_time, current_time + update_interval/1000, samples_to_generate)
    new_eeg_data = generate_synthetic_eeg(new_time_points)
    
    # Update buffer
    eeg_buffer = np.concatenate([eeg_buffer, new_eeg_data]) if len(eeg_buffer) > 0 else new_eeg_data
    eeg_buffer = eeg_buffer[-buffer_max_size:]
    
    # Update EEG signal display
    display_samples = min(len(eeg_buffer), fs * window_size)
    display_data = eeg_buffer[-display_samples:]
    display_time = np.linspace(current_time - window_size, current_time, display_samples)
    
    line.set_data(display_time, display_data)
    ax1.set_xlim(max(0, current_time - window_size), current_time)
    
    # Calculate alpha power
    current_alpha_power = 0
    if len(eeg_buffer) >= min_samples_for_analysis:
        analysis_data = eeg_buffer[-fs*2:]
        current_alpha_power = calculate_alpha_power(analysis_data, fs)
    
    # If manual alpha is active, override the calculated power
    if manual_alpha_active:
        current_alpha_power = manual_alpha_power
    
    # Update alpha power history
    time_index = min(int(current_time * 10), len(alpha_power) - 1)
    if time_index >= 0:
        alpha_power[time_index] = current_alpha_power
        power_line.set_data(power_x[:time_index+1], alpha_power[:time_index+1])
        ax2.set_xlim(0, max(window_size, current_time))
    
    # ==================== CONTROL LOGIC ====================
    buffer_size = len(eeg_buffer)
    
    if buffer_size < min_samples_for_analysis:
        update_bulb_display("BUFFERING", current_alpha_power, buffer_size)
        return line, power_line
    
    if current_time > refractory_end:
        if current_alpha_power > threshold:
            if state == "IDLE":
                state = "RISING"
                hold_start_time = current_time
                update_bulb_display(state, current_alpha_power, buffer_size)
            elif state == "RISING" and (current_time - hold_start_time >= 1.5):
                bulb_on = not bulb_on
                state = "TRIGGERED"
                refractory_end = current_time + 3.0
                update_bulb_display(state, current_alpha_power, buffer_size)
                root.after(300, lambda: update_bulb_display("ON", current_alpha_power, buffer_size))
        else:
            if state == "RISING":
                state = "IDLE"
            update_bulb_display(state, current_alpha_power, buffer_size)
    else:
        update_bulb_display("REFractORY", current_alpha_power, buffer_size)
    
    return line, power_line

# ==================== START THE SIMULATION ====================
print("Starting EEG Alpha Control Simulation with MANUAL CONTROL...")
print("Keyboard Controls:")
print("  A      - Activate alpha waves (2 seconds)")
print("  SPACE  - Manually toggle the light bulb")
print("  R      - Reset manual control")
print("")
print("You can also use the buttons below the bulb!")

last_update_time = time.time()

# Create the animation
try:
    animation = FuncAnimation(fig, update_animation_frame, 
                             interval=update_interval, 
                             blit=False,
                             cache_frame_data=False)
    plt.tight_layout()
    plt.subplots_adjust(top=0.9)
    plt.show()
except Exception as e:
    print(f"Animation error: {e}")

# Cleanup
try:
    root.destroy()
except:
    pass
print("Simulation ended")