import socket
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext


APP_NAME = "LANtern Chat"
DEFAULT_PORT = 50505
BUFFER_SIZE = 4096


class ChatApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("760x560")
        self.root.minsize(640, 460)

        self.server_socket = None
        self.connection = None
        self.client_socket = None
        self.running = False
        self.mode = None

        self.local_ip = self.get_local_ip()

        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def build_ui(self):
        self.root.configure(bg="#f5f7fb")

        title = tk.Label(
            self.root,
            text=APP_NAME,
            font=("Segoe UI", 22, "bold"),
            bg="#f5f7fb",
            fg="#14213d",
        )
        title.pack(pady=(16, 4))

        subtitle = tk.Label(
            self.root,
            text="Offline chat for people on the same Wi-Fi or local network",
            font=("Segoe UI", 10),
            bg="#f5f7fb",
            fg="#4a5568",
        )
        subtitle.pack(pady=(0, 12))

        setup_frame = tk.Frame(self.root, bg="#ffffff", highlightbackground="#d8dee9", highlightthickness=1)
        setup_frame.pack(fill="x", padx=18, pady=(0, 12))

        local_ip_label = tk.Label(
            setup_frame,
            text=f"Your local IP: {self.local_ip}",
            font=("Consolas", 11),
            bg="#ffffff",
            fg="#1a202c",
        )
        local_ip_label.grid(row=0, column=0, columnspan=5, sticky="w", padx=12, pady=(12, 8))

        tk.Label(setup_frame, text="Host IP:", bg="#ffffff", fg="#2d3748").grid(row=1, column=0, padx=(12, 4), pady=(0, 12))
        self.host_entry = tk.Entry(setup_frame, font=("Consolas", 11), width=18)
        self.host_entry.grid(row=1, column=1, sticky="w", padx=(0, 10), pady=(0, 12))

        tk.Label(setup_frame, text="Port:", bg="#ffffff", fg="#2d3748").grid(row=1, column=2, padx=(0, 4), pady=(0, 12))
        self.port_entry = tk.Entry(setup_frame, font=("Consolas", 11), width=8)
        self.port_entry.insert(0, str(DEFAULT_PORT))
        self.port_entry.grid(row=1, column=3, sticky="w", padx=(0, 10), pady=(0, 12))

        self.host_button = tk.Button(setup_frame, text="Host Room", command=self.host_room, width=12)
        self.host_button.grid(row=1, column=4, padx=(0, 8), pady=(0, 12))

        self.join_button = tk.Button(setup_frame, text="Join Room", command=self.join_room, width=12)
        self.join_button.grid(row=1, column=5, padx=(0, 12), pady=(0, 12))

        setup_frame.columnconfigure(1, weight=1)

        self.status_var = tk.StringVar(value="Ready. Host a room or join another computer.")
        status = tk.Label(
            self.root,
            textvariable=self.status_var,
            font=("Segoe UI", 10),
            bg="#f5f7fb",
            fg="#2b6cb0",
            anchor="w",
        )
        status.pack(fill="x", padx=20, pady=(0, 6))

        self.chat_box = scrolledtext.ScrolledText(
            self.root,
            state="disabled",
            wrap="word",
            font=("Segoe UI", 10),
            bg="#ffffff",
            fg="#1a202c",
            relief="solid",
            borderwidth=1,
        )
        self.chat_box.pack(fill="both", expand=True, padx=18, pady=(0, 12))

        message_frame = tk.Frame(self.root, bg="#f5f7fb")
        message_frame.pack(fill="x", padx=18, pady=(0, 16))

        self.message_entry = tk.Entry(message_frame, font=("Segoe UI", 11))
        self.message_entry.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.message_entry.bind("<Return>", lambda _event: self.send_message())

        self.send_button = tk.Button(message_frame, text="Send", command=self.send_message, width=10, state="disabled")
        self.send_button.pack(side="right")

    def get_local_ip(self):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
                probe.connect(("192.0.2.1", 80))
                return probe.getsockname()[0]
        except OSError:
            return socket.gethostbyname(socket.gethostname())

    def get_port(self):
        try:
            port = int(self.port_entry.get().strip())
            if not 1 <= port <= 65535:
                raise ValueError
            return port
        except ValueError:
            messagebox.showerror("Invalid port", "Use a port number between 1 and 65535.")
            return None

    def host_room(self):
        port = self.get_port()
        if port is None:
            return

        self.shutdown_network()
        self.running = True
        self.mode = "host"
        self.lock_setup_controls()
        self.append_chat("System", f"Hosting on {self.local_ip}:{port}. Waiting for someone to join...")
        self.status_var.set("Hosting room. Share your local IP with the other computer.")

        threading.Thread(target=self.accept_client, args=(port,), daemon=True).start()

    def accept_client(self, port):
        try:
            self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.server_socket.bind(("", port))
            self.server_socket.listen(1)
            connection, address = self.server_socket.accept()
            self.connection = connection
            self.root.after(0, self.on_connected, f"Connected to {address[0]}.")
            self.receive_loop(connection)
        except OSError as exc:
            if self.running:
                self.root.after(0, self.show_network_error, f"Could not host room: {exc}")

    def join_room(self):
        host = self.host_entry.get().strip()
        port = self.get_port()
        if not host:
            messagebox.showerror("Missing host IP", "Enter the host computer's local IP address.")
            return
        if port is None:
            return

        self.shutdown_network()
        self.running = True
        self.mode = "client"
        self.lock_setup_controls()
        self.append_chat("System", f"Connecting to {host}:{port}...")
        self.status_var.set("Trying to join room...")

        threading.Thread(target=self.connect_to_host, args=(host, port), daemon=True).start()

    def connect_to_host(self, host, port):
        try:
            self.client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.client_socket.connect((host, port))
            self.connection = self.client_socket
            self.root.after(0, self.on_connected, f"Connected to {host}.")
            self.receive_loop(self.client_socket)
        except OSError as exc:
            if self.running:
                self.root.after(0, self.show_network_error, f"Could not join room: {exc}")

    def on_connected(self, message):
        self.status_var.set(message)
        self.send_button.config(state="normal")
        self.message_entry.focus_set()
        self.append_chat("System", message)

    def receive_loop(self, sock):
        while self.running:
            try:
                data = sock.recv(BUFFER_SIZE)
                if not data:
                    break
                text = data.decode("utf-8", errors="replace")
                self.root.after(0, self.append_chat, "Friend", text)
            except OSError:
                break

        if self.running:
            self.root.after(0, self.show_network_error, "Connection closed.")

    def send_message(self):
        text = self.message_entry.get().strip()
        if not text or not self.connection:
            return

        try:
            self.connection.sendall(text.encode("utf-8"))
            self.append_chat("You", text)
            self.message_entry.delete(0, tk.END)
        except OSError as exc:
            self.show_network_error(f"Could not send message: {exc}")

    def append_chat(self, sender, text):
        self.chat_box.config(state="normal")
        self.chat_box.insert(tk.END, f"{sender}: {text}\n")
        self.chat_box.see(tk.END)
        self.chat_box.config(state="disabled")

    def lock_setup_controls(self):
        self.host_button.config(state="disabled")
        self.join_button.config(state="disabled")
        self.host_entry.config(state="disabled")
        self.port_entry.config(state="disabled")

    def unlock_setup_controls(self):
        self.host_button.config(state="normal")
        self.join_button.config(state="normal")
        self.host_entry.config(state="normal")
        self.port_entry.config(state="normal")
        self.send_button.config(state="disabled")

    def show_network_error(self, message):
        self.append_chat("System", message)
        self.status_var.set(message)
        self.shutdown_network()
        self.unlock_setup_controls()

    def shutdown_network(self):
        self.running = False

        for sock in (self.connection, self.client_socket, self.server_socket):
            if sock:
                try:
                    sock.close()
                except OSError:
                    pass

        self.connection = None
        self.client_socket = None
        self.server_socket = None

    def on_close(self):
        self.shutdown_network()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = ChatApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
