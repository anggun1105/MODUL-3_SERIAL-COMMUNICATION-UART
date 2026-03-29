import queue
import threading
import time
import tkinter as tk
from tkinter import ttk, messagebox

import serial
from serial.tools import list_ports


class UartGui:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("STM32 USART FTDI Control")
        self.root.geometry("520x420")

        self.serial_port = None
        self.read_thread = None
        self.running = False
        self.connecting = False
        self.rx_queue = queue.Queue()

        self.led1_var = tk.StringVar(value="OFF")
        self.led2_var = tk.StringVar(value="OFF")
        self.sw1_var = tk.StringVar(value="RELEASED")
        self.sw2_var = tk.StringVar(value="RELEASED")
        self.status_var = tk.StringVar(value="Disconnected")

        self.port_var = tk.StringVar()
        self.baud_var = tk.StringVar(value="115200")

        self._build_ui()
        self._refresh_ports()
        self._poll_queue()

    def _build_ui(self):
        top = ttk.LabelFrame(self.root, text="Connection")
        top.pack(fill="x", padx=10, pady=8)

        ttk.Label(top, text="COM Port:").grid(row=0, column=0, padx=6, pady=6, sticky="w")
        self.port_combo = ttk.Combobox(top, textvariable=self.port_var, width=18, state="readonly")
        self.port_combo.grid(row=0, column=1, padx=6, pady=6)

        ttk.Button(top, text="Refresh", command=self._refresh_ports).grid(row=0, column=2, padx=6, pady=6)

        ttk.Label(top, text="Baud:").grid(row=0, column=3, padx=6, pady=6, sticky="w")
        ttk.Entry(top, textvariable=self.baud_var, width=10).grid(row=0, column=4, padx=6, pady=6)

        self.connect_btn = ttk.Button(top, text="Connect", command=self._toggle_connection)
        self.connect_btn.grid(row=0, column=5, padx=6, pady=6)

        control = ttk.LabelFrame(self.root, text="LED Control")
        control.pack(fill="x", padx=10, pady=8)

        ttk.Button(control, text="LED1 ON", command=lambda: self._send_cmd("LED1 ON")).grid(row=0, column=0, padx=8, pady=8)
        ttk.Button(control, text="LED1 OFF", command=lambda: self._send_cmd("LED1 OFF")).grid(row=0, column=1, padx=8, pady=8)
        ttk.Button(control, text="LED2 ON", command=lambda: self._send_cmd("LED2 ON")).grid(row=0, column=2, padx=8, pady=8)
        ttk.Button(control, text="LED2 OFF", command=lambda: self._send_cmd("LED2 OFF")).grid(row=0, column=3, padx=8, pady=8)
        ttk.Button(control, text="GET STATUS", command=lambda: self._send_cmd("GET")).grid(row=0, column=4, padx=8, pady=8)

        mon = ttk.LabelFrame(self.root, text="Monitoring")
        mon.pack(fill="both", expand=True, padx=10, pady=8)

        ttk.Label(mon, text="LED1:").grid(row=0, column=0, padx=8, pady=8, sticky="w")
        ttk.Label(mon, textvariable=self.led1_var).grid(row=0, column=1, padx=8, pady=8, sticky="w")

        ttk.Label(mon, text="LED2:").grid(row=1, column=0, padx=8, pady=8, sticky="w")
        ttk.Label(mon, textvariable=self.led2_var).grid(row=1, column=1, padx=8, pady=8, sticky="w")

        ttk.Label(mon, text="SW1:").grid(row=2, column=0, padx=8, pady=8, sticky="w")
        ttk.Label(mon, textvariable=self.sw1_var).grid(row=2, column=1, padx=8, pady=8, sticky="w")

        ttk.Label(mon, text="SW2:").grid(row=3, column=0, padx=8, pady=8, sticky="w")
        ttk.Label(mon, textvariable=self.sw2_var).grid(row=3, column=1, padx=8, pady=8, sticky="w")

        self.log_box = tk.Text(mon, height=10, width=60)
        self.log_box.grid(row=4, column=0, columnspan=4, padx=8, pady=8, sticky="nsew")
        mon.grid_rowconfigure(4, weight=1)
        mon.grid_columnconfigure(3, weight=1)

        bottom = ttk.Frame(self.root)
        bottom.pack(fill="x", padx=10, pady=6)
        ttk.Label(bottom, textvariable=self.status_var).pack(side="left")

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _log(self, text: str):
        now = time.strftime("%H:%M:%S")
        self.log_box.insert("end", f"[{now}] {text}\n")
        # Keep log size bounded so UI stays responsive over long sessions.
        total_lines = int(float(self.log_box.index("end-1c").split(".")[0]))
        if total_lines > 500:
            self.log_box.delete("1.0", "200.0")
        self.log_box.see("end")

    def _refresh_ports(self):
        ports = [p.device for p in list_ports.comports()]
        self.port_combo["values"] = ports
        if ports:
            if self.port_var.get() not in ports:
                self.port_var.set(ports[0])
        else:
            self.port_var.set("")

    def _toggle_connection(self):
        if self.connecting:
            return

        if self.serial_port and self.serial_port.is_open:
            self._disconnect()
        else:
            self._connect()

    def _connect(self):
        port = self.port_var.get().strip()
        if not port:
            messagebox.showwarning("Port not selected", "Please choose a COM port first.")
            return

        try:
            baud = int(self.baud_var.get().strip())
        except ValueError:
            messagebox.showerror("Invalid baud", "Baud rate must be a number.")
            return

        self.connecting = True
        self.connect_btn.config(text="Connecting...", state="disabled")
        self.status_var.set(f"Connecting: {port} @ {baud}")
        self._log(f"Connecting to {port} @ {baud}")

        thread = threading.Thread(target=self._connect_worker, args=(port, baud), daemon=True)
        thread.start()

    def _connect_worker(self, port: str, baud: int):
        try:
            port_obj = serial.Serial(
                port=port,
                baudrate=baud,
                timeout=0.2,
                write_timeout=0.2,
                xonxoff=False,
                rtscts=False,
                dsrdtr=False,
            )
            self.root.after(0, lambda: self._on_connected(port_obj, port, baud))
        except Exception as exc:
            self.root.after(0, lambda: self._on_connect_failed(str(exc)))

    def _on_connected(self, port_obj: serial.Serial, port: str, baud: int):
        self.serial_port = port_obj
        self.connecting = False

        self.running = True
        self.read_thread = threading.Thread(target=self._reader_loop, daemon=True)
        self.read_thread.start()

        self.connect_btn.config(text="Disconnect", state="normal")
        self.status_var.set(f"Connected: {port} @ {baud}")
        self._log("Connected")
        self._send_cmd("GET")

    def _on_connect_failed(self, err_text: str):
        self.connecting = False
        self.connect_btn.config(text="Connect", state="normal")
        self.status_var.set("Disconnected")
        self._log(f"Connect failed: {err_text}")
        messagebox.showerror("Connection error", err_text)

    def _disconnect(self):
        self.connecting = False
        self.running = False
        if self.serial_port:
            try:
                self.serial_port.close()
            except Exception:
                pass
        self.serial_port = None

        self.connect_btn.config(text="Connect", state="normal")
        self.status_var.set("Disconnected")
        self._log("Disconnected")

    def _send_cmd(self, cmd: str):
        if not self.serial_port or not self.serial_port.is_open:
            return

        try:
            self.serial_port.write((cmd + "\n").encode("ascii"))
            self._log(f"TX: {cmd}")
        except Exception as exc:
            self._log(f"Write error: {exc}")
            self._disconnect()

    def _reader_loop(self):
        while self.running and self.serial_port and self.serial_port.is_open:
            try:
                line = self.serial_port.readline().decode("ascii", errors="ignore").strip()
                if line:
                    self.rx_queue.put(line)
            except Exception as exc:
                self.rx_queue.put(f"ERR_READER,{exc}")
                break

        self.running = False

    def _parse_status(self, line: str):
        # Expected format: STAT,led1,led2,sw1,sw2
        parts = line.split(",")
        if len(parts) != 5:
            self._log(f"Bad status format: {line}")
            return

        try:
            led1 = parts[1] == "1"
            led2 = parts[2] == "1"
            sw1 = parts[3] == "1"
            sw2 = parts[4] == "1"
        except Exception:
            self._log(f"Bad status values: {line}")
            return

        self.led1_var.set("ON" if led1 else "OFF")
        self.led2_var.set("ON" if led2 else "OFF")
        self.sw1_var.set("PRESSED" if sw1 else "RELEASED")
        self.sw2_var.set("PRESSED" if sw2 else "RELEASED")

    def _poll_queue(self):
        processed = 0
        max_per_tick = 100

        while processed < max_per_tick:
            try:
                line = self.rx_queue.get_nowait()
            except queue.Empty:
                break

            processed += 1

            if line.startswith("STAT,"):
                self._parse_status(line)
            else:
                self._log(f"RX: {line}")

        self.root.after(50, self._poll_queue)

    def _on_close(self):
        self._disconnect()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = UartGui(root)
    root.mainloop()


if __name__ == "__main__":
    main()
