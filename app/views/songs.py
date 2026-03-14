import tkinter as tk
from tkinter import messagebox
#from google.cloud import firestore

#opening the song view window
def get_song_view(parent_frame, db):
    for widget in parent_frame.winfo_children():
        widget.destroy()

    tk.Label(
        parent_frame,
        text="Songs",
        font=("arial", 24),
        bg="light blue"
    ).pack(pady=10)

    search_var = tk.StringVar()
    tk.Button(
        parent_frame,
        text="+ Add New Song",
        command=lambda: open_song_form(),
        bg="white"
        ).pack(pady=10)

    tk.Label(parent_frame, text="Search songs:", bg="light blue").pack()

    search_entry = tk.Entry(parent_frame, textvariable=search_var,width=30)
    search_entry.pack(pady=5)
    search_entry.insert(0, "Search...")

    #clearing the search
    def clear_search_placeholder(event):
        if search_entry.get() == "Search...":
            search_entry.delete(0, tk.END)
            search_entry.config(fg="black")

    #retore the search
    def restore_search_placeholder(event):
        if search_entry.get().strip() == "":
            search_entry.insert(0, "Search...")
            search_entry.config(fg="gray")

    search_entry.bind("<FocusIn>", clear_search_placeholder)
    search_entry.bind("<FocusOut>", restore_search_placeholder)

    results_frame = tk.Frame(parent_frame, bg="light blue")
    results_frame.pack(fill="both", expand=True)

    #create local cache to avoid multiple db calls when searching
    song_cache = []
    artist_cache = []
    album_cache = []

    #load songs from the database ans Cache them... caching is used to limit number of calls to the database
    def load_songs():
        nonlocal song_cache, artist_cache, album_cache
        song_cache = []
        artist_cache = []
        album_cache = []

        for doc in db.collection("songs").stream():   #db.collection is how it knows to attache to the db (firestore)
            song = doc.to_dict()
            song['id'] = doc.id
            song_cache.append(song)

        for doc in db.collection("artists").stream():
            artist = doc.to_dict()
            artist['id'] = doc.id
            artist_cache.append(artist)

        for doc in db.collection("albums").stream():
            album = doc.to_dict()
            album['id'] = doc.id
            album_cache.append(album)

        album_cache.sort(key=lambda a: a.get("title", "").lower())

    load_songs()

    # Song form for editing nd creating
    def open_song_form(song_id=None, current_data=None):
        if current_data is None:
            current_data = {"album_ids": []}
        original_album_ids = list(current_data.get("album_ids", []))
        form_win = tk.Toplevel()
        form_win.title("Edit Song" if song_id else "Add New Song")
        form_win.geometry("350x500")

        tk.Label(form_win, text="Song Title:").pack(pady=5)
        title_entry = tk.Entry(form_win)
        title_entry.pack()

        if current_data:
            title_entry.insert(0, current_data.get("title", ""))

        # have artist dropdown
        tk.Label(form_win, text="Artist:").pack(pady=5)

        artist_var = tk.StringVar()
        artist_names = [a.get("name") for a in artist_cache]

        if artist_names:
            artist_menu = tk.OptionMenu(form_win, artist_var, artist_names[0], *artist_names)
            if current_data:
                artist_var.set(
                    next(
                        (a["name"] for a in artist_cache if a["id"] == current_data.get("artist_id")),
                        artist_names[0]
                    )
                )
        else:
            artist_menu = tk.OptionMenu(form_win, artist_var, "No Artists Found")
            artist_var.set("No Artists Found")

        artist_menu.pack()

        #have album dropdown
        tk.Label(form_win, text="Albums:", font=("Arial", 12)).pack(pady=5)

        album_list_frame = tk.Frame(form_win)
        album_list_frame.pack(fill="both", expand=False)

         #refreshing the album list
        def refresh_album_list():
            for w in album_list_frame.winfo_children():
                w.destroy()

            current_album_ids = current_data.get("album_ids", []) if current_data else []

            for alb in album_cache:
                if alb["id"] in current_album_ids:
                    row = tk.Frame(album_list_frame)
                    row.pack(fill="x", pady=2, padx=10)

                    tk.Label(
                        row,
                        text=alb.get("title", "Untitled Album"),
                        anchor="w"
                    ).pack(side="left", expand=True)

                    tk.Button(
                        row,
                        text="Remove",
                        command=lambda a_id=alb["id"]: remove_album(a_id)
                    ).pack(side="right")

        #function to remove the album from the song
        def remove_album(album_id):
            current_data["album_ids"] = [
                alb for alb in current_data.get("album_ids", []) if alb != album_id
            ]

            if song_id:
                album_ref = db.collection("albums").document(album_id)
                album_doc = album_ref.get().to_dict() or {}
                tracklist = album_doc.get("tracklist", [])

                new_tracklist = [track for track in tracklist if track["song_id"] != song_id]

                for i, track in enumerate(new_tracklist, start=1):
                    track["order"] = i

                album_ref.update({"tracklist": new_tracklist})
            refresh_album_list()
            refresh_album_search()

        refresh_album_list()

        #search to add an album
        tk.Label(form_win, text="Add Album:", font=("Arial", 12)).pack(pady=5)

        album_search_var = tk.StringVar()
        album_search_entry = tk.Entry(form_win, textvariable=album_search_var, width=30, fg="gray")
        album_search_entry.pack(pady=5)
        album_search_entry.insert(0, "Add album...")

        def clear_album_placeholder(event):
            if album_search_entry.get() == "Add album...":
                album_search_entry.delete(0, tk.END)
                album_search_entry.config(fg="black")

        def restore_album_placeholder(event):
            if album_search_entry.get().strip() == "":
                album_search_entry.insert(0, "Add album...")
                album_search_entry.config(fg="gray")

        album_search_entry.bind("<FocusIn>", clear_album_placeholder)
        album_search_entry.bind("<FocusOut>", restore_album_placeholder)

        album_search_results = tk.Frame(form_win)
        album_search_results.pack(fill="both", expand=True)

        album_search_delay = 250
        album_search_job = None

        def on_album_search_change(*args):
            nonlocal album_search_job
            if album_search_job:
                form_win.after_cancel(album_search_job)
            album_search_job = form_win.after(album_search_delay, refresh_album_search)

        def refresh_album_search():
            for w in album_search_results.winfo_children():
                w.destroy()

            query = album_search_var.get().lower().strip()
            if query == "" or query == "add album...":
                return

            current_album_ids = current_data.get("album_ids", []) if current_data else []

            for alb in album_cache:
                if alb["id"] in current_album_ids:
                    continue
                if query in alb.get("title", "").lower():
                    row = tk.Frame(album_search_results)
                    row.pack(fill="x", pady=2, padx=10)

                    tk.Label(
                        row,
                        text=alb.get("title", "Untitled Album"),
                        anchor="w"
                    ).pack(side="left", expand=True)

                    tk.Button(
                        row,
                        text="Add",
                        command=lambda a_id=alb["id"]: add_album(a_id)
                    ).pack(side="right")

        #add album to song
        def add_album(album_id):
            current_data.setdefault("album_ids", []).append(album_id)

            if song_id:
                album_ref = db.collection("albums").document(album_id)
                album_doc = album_ref.get().to_dict() or {}
                tracklist = album_doc.get("tracklist", [])

                if not any(track["song_id"] == song_id for track in tracklist):
                    tracklist.append({"song_id": song_id, "order": len(tracklist) + 1})
                    album_ref.update({"tracklist": tracklist})

            refresh_album_list()
            refresh_album_search()

        album_search_var.trace_add("write", on_album_search_change)

        #duration
        tk.Label(form_win, text="Duration (seconds):").pack(pady=5)
        duration_entry = tk.Entry(form_win)
        duration_entry.pack()
        if current_data:
            duration_entry.insert(0, current_data.get('duration', ''))

        #save song
        def save_data():
            selected_artist = next((a for a in artist_cache if a["name"] == artist_var.get()), None)
            new_album_ids = current_data.get("album_ids", [])

            data = {
                "title": title_entry.get(),
                "artist_id": selected_artist["id"] if selected_artist else None,
                "album_ids": current_data.get("album_ids", []),
                "duration": int(duration_entry.get()) if duration_entry.get().isdigit() else 0
            }

            #edit existing song
            if song_id:
                db.collection("songs").document(song_id).update(data)

                added = set(new_album_ids) - set(original_album_ids)
                removed = set(original_album_ids) - set(new_album_ids)

                # Add to new albums
                for alb_id in added:
                    album_ref = db.collection("albums").document(alb_id)
                    album_doc = album_ref.get().to_dict() or {}
                    tracklist = album_doc.get("tracklist", [])
                    tracklist.append({"song_id": song_id, "order": len(tracklist) + 1})
                    album_ref.update({"tracklist": tracklist})

                # Remove from removed albums
                for alb_id in removed:
                    album_ref = db.collection("albums").document(alb_id)
                    album_doc = album_ref.get().to_dict() or {}
                    tracklist = album_doc.get("tracklist", [])
                    new_tracklist = [track for track in tracklist if track["song_id"] != song_id]
                    for i, track in enumerate(new_tracklist, start=1):
                        track["order"] = i
                    album_ref.update({"tracklist": new_tracklist})
            else:
                ref = db.collection("songs").document()
                ref.set(data)
                new_song_id = ref.id

                for alb_id in new_album_ids:
                    album_ref = db.collection("albums").document(alb_id)
                    album_doc = album_ref.get().to_dict() or {}
                    tracklist = album_doc.get("tracklist", [])
                    tracklist.append({"song_id": new_song_id, "order": len(tracklist) + 1})
                    album_ref.update({"tracklist": tracklist})

            form_win.destroy()
            load_songs()
            refresh_results()

        #function to save and add another song without closing the window
        def save_and_add_another():
            nonlocal song_id
            song_id = None
            selected_artist = next((a for a in artist_cache if a["name"] == artist_var.get()), None)

            new_album_ids = current_data.get("album_ids", [])

            data = {
                "title": title_entry.get(),
                "artist_id": selected_artist["id"] if selected_artist else None,
                "album_ids": new_album_ids,
                "duration": int(duration_entry.get()) if duration_entry.get().isdigit() else 0
            }

            # Create song
            ref = db.collection("songs").document()
            ref.set(data)
            new_song_id = ref.id

            # Add to album tracklists
            for alb_id in new_album_ids:
                album_ref = db.collection("albums").document(alb_id)
                album_doc = album_ref.get().to_dict() or {}
                tracklist = album_doc.get("tracklist", [])
                tracklist.append({"song_id": new_song_id, "order": len(tracklist) + 1})
                album_ref.update({"tracklist": tracklist})

            # Reset form
            title_entry.delete(0, tk.END)
            duration_entry.delete(0, tk.END)
            current_data["album_ids"] = []
            refresh_album_list()
            refresh_album_search()

        tk.Button(form_win, text="Save", command=save_data, bg="green", fg="white").pack(pady=20)
        tk.Button(form_win, text="Save + Add Another", command=save_and_add_another, bg="blue", fg="white").pack(pady=5)

    # Delete song from db function
    def delete_song(song_id):
        if messagebox.askyesno("Confirm", "Delete this song?"):
            db.collection("songs").document(song_id).delete()
            refresh_results()

    # Refresh function - clear existing then build new
    def refresh_results(*args):
        for widget in results_frame.winfo_children():
            widget.destroy()

        table_container = tk.Frame(results_frame, bg="light blue")
        table_container.pack(pady=10)

        table = tk.Frame(table_container, bg="light blue")
        table.pack()

        #header
        header = tk.Frame(table, bg="light blue")
        header.pack(pady=(0, 5))

        tk.Label(header, text="Song", font=("Arial", 14, "bold"), bg="light blue", anchor="center", width=20)\
            .pack(side="left")
        tk.Label(header, text="Artist", font=("Arial", 14, "bold"), bg="light blue", anchor="w", width=20)\
            .pack(side="left")
        tk.Label(header, text="Albums", font=("Arial", 14, "bold"), bg="light blue", anchor="w", width=25)\
            .pack(side="left")

        # spacer so buttons don't collide with columns
        tk.Label(header, text="", bg="light blue", width=8).pack(side="left")

        search_text = search_var.get().lower()
        if search_text =="search...":
            search_text = ""
        count = 0

        #shows songs in the search by looping through the song, filtering the songs, creating table, doing the same with artists and albums
        for song in song_cache:
            if search_text in song.get('title', '').lower():
                row = tk.Frame(table, bg="light blue")
                row.pack(pady=5)

                #song title
                tk.Label(
                    row,
                    text=song.get('title', 'Untitled'),
                    font=("Arial", 12),
                    bg="light blue",
                    anchor="w",
                    width=20
                ).pack(side="left")

                #artist name
                artist_name = next(
                    (art["name"] for art in artist_cache if art["id"] == song.get("artist_id")),
                    "Unknown Artist"
                )

                tk.Label(
                    row,
                    text=artist_name,
                    font=("Arial", 12),
                    bg="light blue",
                    anchor="w",
                    width=20
                ).pack(side="left")

                # find all album titles this song belongs to
                album_titles = [
                    alb["title"]
                    for alb in album_cache
                    if alb["id"] in song.get("album_ids", [])
                ]
                album_text = ", ".join(album_titles) if album_titles else "No Albums"

                tk.Label(
                    row,
                    text=album_text,
                    font=("Arial", 12),
                    bg="light blue",
                    anchor="w",
                    width=25
                ).pack(side="left")

                #buttons
                tk.Button(
                    row, text="View/Edit",
                    command=lambda s=song: open_song_form(s["id"], s)
                    ).pack(side="left", padx=5)

                tk.Button(
                    row, text="Delete", fg="red",
                    command=lambda s=song: delete_song(s["id"])
                    ).pack(side="left")

                count += 1

                if count >= 5:
                    break

    # Live Search
    search_delay = 300  # milliseconds
    search_job = None

    # waits a short time after user stops typing before running the search instead of searching every keystroke
    def on_search_change(*args):
        nonlocal search_job
        if search_job:
            parent_frame.after_cancel(search_job)
        search_job = parent_frame.after(search_delay, refresh_results)

    search_var.trace_add("write", on_search_change)

    refresh_results()