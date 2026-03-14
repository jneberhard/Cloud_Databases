import tkinter as tk
from tkinter import messagebox
from google.cloud import firestore

#build album page using Tkinter
def get_album_view(parent_frame, db):
    for widget in parent_frame.winfo_children():
        widget.destroy()

    #header
    tk.Label(
        parent_frame,
        text="Albums",
        font=("arial", 24),
        bg="light blue"
    ).pack(pady=10)

    #search bar
    search_var = tk.StringVar()
    tk.Label(parent_frame, text="Search Albums:", bg="light blue").pack()
    search_entry = tk.Entry(parent_frame, textvariable=search_var, width=30, fg="gray")
    search_entry.pack(pady=5)
    search_entry.insert(0, "Search...")

    def clear_search_placeholder(event):
        if search_entry.get() == "Search...":
            search_entry.delete(0, tk.END)
            search_entry.config(fg="black")

    def restore_search_placeholder(event):
        if search_entry.get().strip() == "":
            search_entry.insert(0, "Search...")
            search_entry.config(fg="gray")

    search_entry.bind("<FocusIn>", clear_search_placeholder)
    search_entry.bind("<FocusOut>", restore_search_placeholder)

    #add new album button
    tk.Button(
        parent_frame,
        text="+ Add New Album",
        bg="white",
        command=lambda: open_album_form()
    ).pack(pady=10)

    #sort - allows to sort by title, year, or artist
    sort_frame = tk.Frame(parent_frame, bg="light blue")
    sort_frame.pack(fill="x", expand=True)

    tk.Label(sort_frame, text="Sort:", bg="light blue").pack(side="left", padx=5)

    sort_var = tk.StringVar(value="Sort by Title")
    sort_options = ["Sort by Title", "Sort by Year", "Sort by Artist"]

    sort_menu = tk.OptionMenu(sort_frame, sort_var, *sort_options)
    sort_menu.pack(side="left")

    #results frame
    results_frame = tk.Frame(parent_frame, bg="light blue")
    results_frame.pack(fill="both", expand=True)

    #load albums, artists, and songs
    def load_data():
        albums = []
        artists = {}
        songs = []

        #load albums
        for doc in db.collection("albums"). stream():
            album = doc.to_dict()
            album['id'] = doc.id
            albums.append(album)

        #load artists
        for doc in db.collection("artists"). stream():
            artist = doc.to_dict()
            artist['id'] = doc.id
            artists[artist["id"]] = artist["name"]

        #load songs
        for doc in db.collection("songs"). stream():
            song = doc.to_dict()
            song['id'] = doc.id
            songs.append(song)


        return albums, artists, songs

    albums_cache, artists_cache, songs_cache = load_data()

    #goes through cached list of songs and returns songs with matching id
    def find_song_by_id(song_id):
        for song in songs_cache:
            if song["id"] == song_id:
                return song
        return None

    #artist logic to find album artist
    def get_album_artist(album):
        tracklist = album.get("tracklist")
        artist_ids = set()

        if tracklist:
            for track in tracklist:
                song = find_song_by_id(track.get("song_id"))
                if song and song.get("artist_id"):
                    artist_ids.add(song["artist_id"])
        else:
            album_id = album["id"]
            for song in songs_cache:
                if album_id in song.get("album_ids", []) and song.get("artist_id"):
                    artist_ids.add(song["artist_id"])

        if len(artist_ids) == 1:
            artist_id = next(iter(artist_ids))
            return artists_cache.get(artist_id, "Unknown Artist")
        if len(artist_ids) > 1:
            return "Various Artists"
        return "Unknown Artist"

    #sorting logic
    def sort_albums(albums):
        mode = sort_var.get()

        if mode == "Sort by Title":
            return sorted(albums, key=lambda a: a.get("title", "").lower())

        if mode == "Sort by Year":
            return sorted(albums, key=lambda a: a.get("year") or 0, reverse=True)

        if mode == "Sort by Artist":
            return sorted(albums, key=lambda a: get_album_artist(a).lower())

        return albums


    #refresh results
    def refresh_results():
        for widget in results_frame.winfo_children():
            widget.destroy()

        query = search_var.get().lower().strip()
        if query == "search...":
            query = ""

        filtered = [
            a for a in albums_cache
            if query in a.get("title", "").lower()
        ]

        sorted_albums = sort_albums(filtered)

        for album in sorted_albums:
            row = tk.Frame(results_frame, bg="light blue")
            row.pack(fill="x", padx=40, pady=5)

            title = album.get("title", "Untitled")
            year = album.get("year", "N/A")
            artist = get_album_artist(album)

            tk.Label(
                row,
                text=f"{title} ({year}) - {artist}",
                font=("Arial", 14),
                bg="light blue",
                anchor="w"
            ).pack(side="left", expand=True)

            tk.Button(
                row,
                text="View/Edit",
                command=lambda a=album: open_album_form(a)
            ).pack(side="left", padx=5)

            tk.Button(
                row,
                text="Delete",
                fg="red",
                command=lambda a_id=album["id"]: delete_album(a_id)
            ).pack(side="left")

    #delete album
    def delete_album(album_id):
        if messagebox.askyesno("Confirm", "Delete this album?"):
            db.collection("albums").document(album_id).delete()
            refresh_view()


    #refresh_view
    def refresh_view():
        nonlocal albums_cache, artists_cache, songs_cache
        albums_cache, artists_cache, songs_cache = load_data()
        refresh_results()

    #open album form - build and display add/edit window for albums.. makes the tracklist - scrollable
    def open_album_form(album=None):
        album_id = album["id"] if album else None

        tracklist = []

        if album and album.get("tracklist"):
            # use existing tracklist
            tracklist = sorted(
                album["tracklist"],
                key=lambda t: t.get("order", 0)
            )
        elif album:
            # build from songs that reference this album via album_ids
            album_songs = [
                s for s in songs_cache
                if album_id in s.get("album_ids", [])
            ]
            album_songs.sort(key=lambda s: s.get("title", "").lower())
            order = 1
            for s in album_songs:
                tracklist.append({"song_id": s["id"], "order": order})
                order += 1

        form_win = tk.Toplevel()
        form_win.title("Edit Album" if album else "Add Album")
        form_win.geometry("500x800")

        # scrollable area
        canvas = tk.Canvas(form_win)
        canvas.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(form_win, orient="vertical", command=canvas.yview)
        scrollbar.pack(side="right", fill="y")

        canvas.configure(yscrollcommand=scrollbar.set)

        # frame inside the box
        form_frame = tk.Frame(canvas)
        canvas.create_window((0, 0), window=form_frame, anchor="nw")

        #update scroll region
        def on_frame_config(event):
            canvas.configure(scrollregion=canvas.bbox("all"))

        form_frame.bind("<Configure>", on_frame_config)

        #title
        tk.Label(form_frame, text="Album Title:").pack(pady=5)
        title_entry = tk.Entry(form_frame, width=40)
        title_entry.pack()
        if album:
            title_entry.insert(0, album.get("title", ""))

        #year
        tk.Label(form_frame, text="Year:").pack(pady=5)
        year_entry = tk.Entry(form_frame)
        year_entry.pack()
        if album:
            year_entry.insert(0, album.get("year", ""))

        #genre
        tk.Label(form_frame, text="Genre:").pack(pady=5)
        genre_entry = tk.Entry(form_frame)
        genre_entry.pack()
        if album:
            genre_entry.insert(0, album.get("genre", ""))

        # Songs section
        tk.Label(form_frame, text="Songs in this Album:", font=("Arial", 14)).pack(pady=10)

        song_list_frame = tk.Frame(form_frame)
        song_list_frame.pack(fill="both", expand=True)

        #change seconds to min:sec
        def format_duration(sec):
            if not sec:
                return "0:00"
            return f"{sec//60}:{sec%60:02d}"

        #sorts the tracklist by the order field
        def normalize_tracklist_orders():
            tracklist.sort(key=lambda track: track.get("order", 0))
            for idx, track in enumerate(tracklist, start=1):
                track["order"] = idx

        #refresh song list
        def refresh_song_list():
            for win in song_list_frame.winfo_children():
                win.destroy()

            if not tracklist:
                tk.Label(
                    song_list_frame,
                    text="No songs in this album yet.",
                    fg="gray"
                ).pack(pady=5)
                return

            normalize_tracklist_orders()
            for index, track in enumerate(tracklist):
                song = find_song_by_id(track["song_id"])
                if not song:
                    continue

                row = tk.Frame(song_list_frame)
                row.pack(fill="x", pady=2, padx=10)

                artist_name = artists_cache.get(song.get("artist_id"), "Unknown Artist")
                duration = format_duration(song.get("duration"))

                tk.Label(
                    row,
                    text=f"{track['order']}. {song.get('title', 'Untitled')} ({duration}) - {artist_name}",
                    anchor="w"
                ).pack(side="left", expand=True)

                # move down
                def make_move_down(i):
                    def _move_down():
                        if i < len(tracklist) - 1:
                            tracklist[i]["order"], tracklist[i+1]["order"] = (
                                tracklist[i+1]["order"],
                                tracklist[i]["order"],
                            )
                            refresh_song_list()
                    return _move_down

                # move up
                def make_move_up(i):
                    def _move_up():
                        if i > 0:
                            tracklist[i]["order"], tracklist[i-1]["order"] = (
                                tracklist[i-1]["order"],
                                tracklist[i]["order"],
                            )
                            refresh_song_list()
                    return _move_up

                # remove
                def make_remove(song_id):
                    def _remove():
                        nonlocal tracklist
                        tracklist = [t for t in tracklist if t["song_id"] != song_id]
                        if album_id:
                            db.collection("songs").document(song_id).update({
                                "album_ids": firestore.ArrayUnion([album_id])
                            })
                        refresh_song_list()
                    return _remove

                tk.Button(row, text="▲", command=make_move_up(index)).pack(side="right", padx=2)
                tk.Button(row, text="▼", command=make_move_down(index)).pack(side="right", padx=2)
                tk.Button(row, text="Remove", command=make_remove(song["id"])).pack(side="right", padx=10)

        refresh_song_list()

        tk.Label(form_frame, text="Search Songs to Add", font=("Arial", 14)).pack(pady=10)

        song_search_var = tk.StringVar()

        # entry with placeholder
        song_search_entry = tk.Entry(form_frame, textvariable=song_search_var, width=40, fg="gray")
        song_search_entry.pack(pady=5)
        song_search_entry.insert(0, "Search song...")

        #placeholder handler
        def clear_placeholder(event):
            if song_search_entry.get() == "Search song...":
                song_search_entry.delete(0, tk.END)
                song_search_entry.config(fg="black")

        #restore the placeholder text
        def restore_placeholder(event):
            if song_search_entry.get().strip() == "":
                song_search_entry.insert(0, "Search song...")
                song_search_entry.config(fg="gray")

        song_search_entry.bind("<FocusIn>", clear_placeholder)
        song_search_entry.bind("<FocusOut>", restore_placeholder)

        song_search_results = tk.Frame(form_frame)
        song_search_results.pack(fill="both", expand=True)

        #debounce setup
        song_search_delay = 250
        song_search_job = None

        #search logic
        def refresh_song_search():
            for win in song_search_results.winfo_children():
                win.destroy()

            query = song_search_var.get().lower().strip()

            # ignore placeholder and empty input
            if query == "" or query == "search song...":
                return

            # build a set of song_ids already in tracklist
            existing_ids = {t["song_id"] for t in tracklist}

            for song in songs_cache:
                if song["id"] in existing_ids:
                    continue

                if query in song.get("title", "").lower():
                    row = tk.Frame(song_search_results, bg="light blue")
                    row.pack(fill="x", pady=2, padx=10)

                    artist_name = artists_cache.get(song.get("artist_id"), "Unknown Artist")
                    duration = format_duration(song.get("duration"))

                    tk.Label(
                        row,
                        text=f"{song.get('title')} ({duration}) - {artist_name}",
                        anchor="w",
                        bg="light blue"
                    ).pack(side="left", expand=True)

                    #add song to tracklist, update firestore, refresh UI
                    def make_add(sid):
                        def _add():
                            order = len(tracklist) + 1
                            tracklist.append({"song_id": sid, "order": order})
                            if album_id:
                                db.collection("songs").document(sid).update({
                                    "album_ids": firestore.ArrayUnion([album_id])
                                })
                            refresh_song_list()
                            refresh_song_search()
                        return _add

                    #appends songs to the album tracklist, updatefirestore, refresh song list, clear search box (faster entry to keep window open.)
                    def make_add_and_continue(sid):
                        def _add_and_continue():
                            order = len(tracklist) + 1
                            tracklist.append({"song_id": sid, "order": order})
                            if album_id:
                                db.collection("songs").document(sid).update({
                                    "album_ids": firestore.ArrayUnion([album_id])
                                })
                            refresh_song_list()
                            # clear search
                            song_search_var.set("")
                            for w in song_search_results.winfo_children():
                                w.destroy()
                        return _add_and_continue

                    tk.Button(
                        row,
                        text="Add",
                        command=make_add(song["id"])
                    ).pack(side="right", padx=5)

                    tk.Button(
                        row,
                        text="Add Another",
                        command=make_add_and_continue(song["id"])
                    ).pack(side="right", padx=5)

        #pause to search until user stops typing
        def on_song_search_change(*args):
            nonlocal song_search_job
            if song_search_job:
                form_frame.after_cancel(song_search_job)
            song_search_job = form_frame.after(song_search_delay, refresh_song_search)

        song_search_var.trace_add("write", on_song_search_change)

        #save, update, attach songs to the album
        def save_album():
            title = title_entry.get().strip()
            year = int(year_entry.get()) if year_entry.get().isdigit() else None
            genre = genre_entry.get().strip()

            normalize_tracklist_orders()
            data = {
                "title": title,
                "year": year,
                "genre": genre,
                "tracklist": tracklist
            }

            if album_id:
                db.collection("albums").document(album_id).update(data)
            else:
                ref = db.collection("albums").document()
                ref.set(data)
                new_album_id = ref.id

                for track in tracklist:
                    db.collection("songs").document(track["song_id"]).update({
                        "album_ids": firestore.ArrayUnion([new_album_id])
                    })

            messagebox.showinfo("Saved", "Album saved successfully.")
            form_win.destroy()
            refresh_view()

        tk.Button(form_frame, text="Save Album", bg="green", fg="white", command=save_album).pack(pady=20)

    search_var.trace_add("write", lambda *args: refresh_results())
    sort_var.trace_add("write", lambda *args: refresh_results())

    refresh_results()