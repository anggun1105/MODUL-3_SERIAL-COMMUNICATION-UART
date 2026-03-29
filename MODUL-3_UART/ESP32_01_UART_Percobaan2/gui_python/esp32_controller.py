#!/usr/bin/env python3
"""
ESP32 LED Control & Switch Monitor GUI
Menggunakan tkinter untuk interface dan pyserial untuk komunikasi UART
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import queue
import time

try:
    import serial
    from serial.tools import list_ports
except ModuleNotFoundError:
    serial = None
    list_ports = None

class ESP32Controller:
    def __init__(self, root):
        self.root = root
        self.root.title("ESP32 LED Control & Switch Monitor")
        self.root.geometry("500x400")
        self.root.resizable(False, False)
        
        # Serial connection
        self.ser = None
        self.port = tk.StringVar(value=self.get_default_port())
        self.baudrate = tk.IntVar(value=115200)
        self.is_connected = False
        self.status_poll_job = None
        
        # Queue untuk thread safety
        self.queue = queue.Queue()
        
        # Status variables
        self.led1_state = tk.BooleanVar(value=False)
        self.led2_state = tk.BooleanVar(value=False)
        self.switch1_state = tk.BooleanVar(value=False)
        self.switch2_state = tk.BooleanVar(value=False)
        
        self.setup_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def get_default_port(self):
        """Pick first detected serial port, fallback to common Windows value."""
        if list_ports is None:
            return "COM13"

        ports = list(list_ports.comports())
        return ports[0].device if ports else "COM13"
        
    def setup_ui(self):
        """Setup user interface"""
        # === Connection Frame ===
        conn_frame = ttk.LabelFrame(self.root, text="Connection", padding=10)
        conn_frame.pack(fill=tk.X, padx=10, pady=5)
        
        ttk.Label(conn_frame, text="Port:").grid(row=0, column=0, sticky=tk.W)
        ttk.Entry(conn_frame, textvariable=self.port, width=15).grid(row=0, column=1, sticky=tk.W, padx=5)
        
        ttk.Label(conn_frame, text="Baudrate:").grid(row=0, column=2, sticky=tk.W, padx=(15, 0))
        ttk.Entry(conn_frame, textvariable=self.baudrate, width=10).grid(row=0, column=3, sticky=tk.W, padx=5)
        
        self.btn_connect = ttk.Button(conn_frame, text="Connect", command=self.connect_serial)
        self.btn_connect.grid(row=0, column=4, padx=5)
        
        self.status_label = ttk.Label(conn_frame, text="● Disconnected", foreground="red")
        self.status_label.grid(row=1, column=0, columnspan=5, sticky=tk.W, pady=(10, 0))
        
        # === LED Control Frame ===
        led_frame = ttk.LabelFrame(self.root, text="LED Control", padding=10)
        led_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # LED1
        ttk.Label(led_frame, text="LED 1:").grid(row=0, column=0, sticky=tk.W)
        self.led1_indicator = tk.Canvas(led_frame, width=20, height=20, bg="white", highlightthickness=1)
        self.led1_indicator.grid(row=0, column=1, padx=5)
        self.draw_indicator(self.led1_indicator, self.led1_state.get())
        
        ttk.Button(led_frame, text="ON", command=lambda: self.send_command("LED1_ON"), width=8).grid(row=0, column=2, padx=5)
        ttk.Button(led_frame, text="OFF", command=lambda: self.send_command("LED1_OFF"), width=8).grid(row=0, column=3, padx=5)
        
        # LED2
        ttk.Label(led_frame, text="LED 2:").grid(row=1, column=0, sticky=tk.W, pady=(15, 0))
        self.led2_indicator = tk.Canvas(led_frame, width=20, height=20, bg="white", highlightthickness=1)
        self.led2_indicator.grid(row=1, column=1, padx=5, pady=(15, 0))
        self.draw_indicator(self.led2_indicator, self.led2_state.get())
        
        ttk.Button(led_frame, text="ON", command=lambda: self.send_command("LED2_ON"), width=8).grid(row=1, column=2, padx=5, pady=(15, 0))
        ttk.Button(led_frame, text="OFF", command=lambda: self.send_command("LED2_OFF"), width=8).grid(row=1, column=3, padx=5, pady=(15, 0))
        
        # === Switch Monitor Frame ===
        sw_frame = ttk.LabelFrame(self.root, text="Switch Monitor", padding=10)
        sw_frame.pack(fill=tk.X, padx=10, pady=5)
        
        # Switch1
        ttk.Label(sw_frame, text="Switch 1:").grid(row=0, column=0, sticky=tk.W)
        self.sw1_indicator = tk.Canvas(sw_frame, width=20, height=20, bg="white", highlightthickness=1)
        self.sw1_indicator.grid(row=0, column=1, padx=5)
        self.draw_indicator(self.sw1_indicator, self.switch1_state.get())
        
        self.sw1_label = ttk.Label(sw_frame, text="Released", foreground="green")
        self.sw1_label.grid(row=0, column=2, sticky=tk.W, padx=10)
        
        # Switch2
        ttk.Label(sw_frame, text="Switch 2:").grid(row=1, column=0, sticky=tk.W, pady=(15, 0))
        self.sw2_indicator = tk.Canvas(sw_frame, width=20, height=20, bg="white", highlightthickness=1)
        self.sw2_indicator.grid(row=1, column=1, padx=5, pady=(15, 0))
        self.draw_indicator(self.sw2_indicator, self.switch2_state.get())
        
        self.sw2_label = ttk.Label(sw_frame, text="Released", foreground="green")
        self.sw2_label.grid(row=1, column=2, sticky=tk.W, padx=10, pady=(15, 0))
        
        # === Log Frame ===
        log_frame = ttk.LabelFrame(self.root, text="Log", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        scrollbar = ttk.Scrollbar(log_frame)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.log_text = tk.Text(log_frame, height=6, width=50, yscrollcommand=scrollbar.set, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.log_text.yview)
        
    def draw_indicator(self, canvas, is_on):
        """Draw LED/Switch indicator on canvas"""
        canvas.delete("all")
        color = "green" if is_on else "red"
        canvas.create_oval(2, 2, 18, 18, fill=color, outline="black")
        
    def connect_serial(self):
        """Connect to serial port"""
        if self.is_connected:
            self.disconnect_serial()
            return

        if serial is None:
            messagebox.showerror(
                "Missing Dependency",
                "pyserial belum ter-install.\nInstall dulu dengan: pip install pyserial"
            )
            return
            
        try:
            self.ser = serial.Serial(
                port=self.port.get(),
                baudrate=self.baudrate.get(),
                timeout=0.1,
                write_timeout=0.2,
                rtscts=False,
                dsrdtr=False
            )

            # Keep DTR/RTS low to avoid unwanted reset on some ESP32 boards.
            self.ser.setDTR(False)
            self.ser.setRTS(False)
            time.sleep(0.2)
            self.ser.reset_input_buffer()
            self.ser.reset_output_buffer()

            self.is_connected = True
            self.status_label.config(text="● Connected", foreground="green")
            self.btn_connect.config(text="Disconnect")
            self.log("Connected to " + self.port.get())
            
            # Start reading thread
            read_thread = threading.Thread(target=self.read_serial, daemon=True)
            read_thread.start()
            
            # Start queue processor
            self.process_queue()
            self.schedule_status_poll()
            
        except Exception as e:
            messagebox.showerror("Connection Error", str(e))
            
    def disconnect_serial(self):
        """Disconnect from serial port"""
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.is_connected = False
        if self.status_poll_job:
            self.root.after_cancel(self.status_poll_job)
            self.status_poll_job = None
        self.status_label.config(text="● Disconnected", foreground="red")
        self.btn_connect.config(text="Connect")
        self.log("Disconnected")
        
    def read_serial(self):
        """Read from serial port (runs in separate thread)"""
        while self.is_connected:
            try:
                if self.ser.in_waiting > 0:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line:
                        self.queue.put(line)
            except:
                pass
                
    def process_queue(self):
        """Process messages from read_serial thread"""
        try:
            while True:
                line = self.queue.get_nowait()
                self.parse_response(line)
        except queue.Empty:
            pass
        
        if self.is_connected:
            self.root.after(100, self.process_queue)

    def schedule_status_poll(self):
        """Request status periodically so GUI stays synced even after serial hiccups."""
        if not self.is_connected:
            return

        self.send_command("STATUS", silent=True)
        self.status_poll_job = self.root.after(500, self.schedule_status_poll)
            
    def parse_response(self, line):
        """Parse response from ESP32"""
        self.log(f"← {line}")
        
        if line.startswith("STATUS:"):
            # Format: STATUS:LED1=0/1,LED2=0/1,SW1=0/1,SW2=0/1
            try:
                data = line.replace("STATUS:", "").split(",")
                for item in data:
                    key, val = item.split("=")
                    val = bool(int(val))
                    
                    if key == "LED1":
                        self.led1_state.set(val)
                        self.draw_indicator(self.led1_indicator, val)
                    elif key == "LED2":
                        self.led2_state.set(val)
                        self.draw_indicator(self.led2_indicator, val)
                    elif key == "SW1":
                        self.switch1_state.set(val)
                        self.draw_indicator(self.sw1_indicator, val)
                        self.sw1_label.config(
                            text="Pressed" if val else "Released",
                            foreground="red" if val else "green"
                        )
                    elif key == "SW2":
                        self.switch2_state.set(val)
                        self.draw_indicator(self.sw2_indicator, val)
                        self.sw2_label.config(
                            text="Pressed" if val else "Released",
                            foreground="red" if val else "green"
                        )
            except Exception as e:
                self.log(f"Parse error: {e}")
                
    def send_command(self, command, silent=False):
        """Send command to ESP32"""
        if not self.is_connected:
            if not silent:
                messagebox.showwarning("Not Connected", "Please connect to serial port first")
            return
            
        try:
            self.ser.write((command + "\n").encode())
            if not silent:
                self.log(f"→ {command}")
        except Exception as e:
            if not silent:
                messagebox.showerror("Send Error", str(e))
            
    def log(self, message):
        """Add message to log"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        
    def on_closing(self):
        """Handle window closing"""
        if self.is_connected:
            self.disconnect_serial()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ESP32Controller(root)
    root.mainloop()
