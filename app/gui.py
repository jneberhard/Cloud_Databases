import tkinter as tk
from PIL import Image, ImageTk
from tkinter import ttk
import os

from app.views.albums import get_album_view
from app.views.songs import get_song_view
from app.views.artists import get_artist_view

import firebase_admin
from firebase_admin import credentials, firestore

# Locate project root and credentials file
BASE_DIR = os.path.dirname(os.path.dirname(__file__))  # Goes up from app/ to project root
CRED_PATH = os.path.join(BASE_DIR, "credentials", "serviceAccountKey.json")

if not os.path.exists(CRED_PATH):
    raise FileNotFoundError(f"Service account key not found at {CRED_PATH}")

# Initialize Firebase
cred = credentials.Certificate(CRED_PATH)
firebase_admin.initialize_app(cred)
db = firestore.client(database_id="default")

def load_image(name, size):
    assets_path = os.path.join(os.path.dirname(__file__), "assets")
    img_path = os.path.join(assets_path, name)

    img = Image.open(img_path)
    img = img.resize(size, Image.LANCZOS)
    return ImageTk.PhotoImage(img)

def create_main_window():
    root = tk.Tk()
    root.title("Music Lovers")
    root.geometry("800x600")
    root.configure(bg="light blue")

    #when clicking on a button, the screen needs to clear in order to show the new screen with the search results
    def clear_content_frame(frame):
        for widget in frame.winfo_children():
            widget.destroy()

    #canvas setup for scroll bar
    canvas = tk.Canvas(root, bg="light blue", highlightthickness=0)
    canvas.pack(side="left", fill="both", expand=True)

    scrollbar = ttk.Scrollbar(root, orient="vertical", command=canvas.yview)
    scrollbar.pack(side="right", fill="y")

    canvas.configure(yscrollcommand=scrollbar.set)

    #frame inside the canvas
    scroll_frame = tk.Frame(canvas, bg="light blue")
    canvas_window = canvas.create_window((0, 0), window=scroll_frame, anchor="nw")

    #updating scroll region
    def update_scroll_region(event=None):
        canvas.configure(scrollregion=canvas.bbox("all"))

    scroll_frame.bind("<Configure>", update_scroll_region)

    def resize_canvas(event=None):
        canvas_width = canvas.winfo_width()
        frame_width = scroll_frame.winfo_reqwidth()

        # center the frame horizontally
        x = (canvas_width - frame_width) // 2
        if x < 0:
            x = 0

        canvas.coords(canvas_window, x, 0)

    canvas.bind("<Configure>", resize_canvas)

    #load images for buttons
    album_img = load_image("album_red.png", (100, 100))
    song_img = load_image("song_red.png", (100, 100))
    artist_img = load_image("artist_red.png", (100, 100))

    root.album_img = album_img
    root.song_img = song_img
    root.artist_img = artist_img

    #labels for the main window
    label1 = tk.Label(
        scroll_frame,
        text="Hello Music Lovers",
        font=("Arial", 24),
        bg="light blue"
        )
    label1.pack(pady=20)

    label2 = tk.Label(
        scroll_frame,
        text="This is your place to explore music, albums, songs and artists.",
        font=("Arial", 14),
        wraplength=400,
        justify="center",
        bg="light blue"
        )
    label2.pack(pady=10)

    label3 = tk.Label(
        scroll_frame,
        text="What would you like to search by?",
        font=("Arial", 18),
        wraplength=400,
        justify="center",
        bg="light blue"
        )
    label3.pack(pady=10)

    #making the labels responsive to window resizing
    def update_label_wrap(event=None):
        scroll_frame.update_idletasks()

        max_width = min(canvas.winfo_width() - 200, 600)
        if max_width < 300:
            max_width = 300

        wrap_width = max_width

        label1.configure(wraplength=wrap_width)
        label2.configure(wraplength=wrap_width)
        label3.configure(wraplength=wrap_width)

        scroll_frame.configure(width=max_width)

    canvas.bind("<Configure>", update_label_wrap)

    #button section/layout
    button_frame = tk.Frame(scroll_frame, bg="light blue")
    button_frame.pack(pady=10)

    content_frame = tk.Frame(scroll_frame, bg="light blue")
    content_frame.pack(fill="both", expand=True)

    #add buttons and images with the buttons on top of the images
    album_button = tk.Button(
        button_frame,
        text="Albums",
        image=album_img,
        compound="top",
        font=("Arial", 14),
        command=lambda: get_album_view(content_frame, db)
        )
    album_button.pack(side="left",padx=20)

    songs_button = tk.Button(
        button_frame,
        text="Songs",
        image=song_img,
        compound="top",
        font=("Arial", 14),
        command=lambda: get_song_view(content_frame, db)
        )
    songs_button.pack(side="left",padx=20)

    artists_button = tk.Button(
        button_frame,
        text="Artists",
        image=artist_img,
        compound="top",
        font=("Arial", 14),
        command=lambda: get_artist_view(content_frame, db)
        )
    artists_button.pack(side="left",padx=20)

    # responsive layout for different window sizes
    def update_layout(event=None):
        width = root.winfo_width()

        if width > 600:
            album_button.pack_forget()
            songs_button.pack_forget()
            artists_button.pack_forget()

            album_button.pack(side="left", padx=20, pady=10)
            songs_button.pack(side="left", padx=20, pady=10)
            artists_button.pack(side="left", padx=20, pady=10)
        else:
            album_button.pack_forget()
            songs_button.pack_forget()
            artists_button.pack_forget()

            album_button.pack(pady=10)
            songs_button.pack(pady=10)
            artists_button.pack(pady=10)

    root.bind("<Configure>", update_layout)

    return root
