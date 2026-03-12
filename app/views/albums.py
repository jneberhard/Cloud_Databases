import tkinter as tk
from tkinter import messagebox
from google.cloud import firestore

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
        command=lambda: open_album_form(parent_frame, db)
    ).pack(pady=10)

    #sort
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

    #artist logic to find album artist
    def get_album_artist(album):
        if album.get("artist_id"):
            return artists_cache.get(album["artist_id"], "Unknown Artist")

        album_id = album["id"]
        song_artists = {
            song.get("artist_id")
            for song in songs_cache
            if album_id in song.get("album_ids", []) and song.get("artist_id")
        }

        if len(song_artists) == 1:
            artist_id = next(iter(song_artists))
            return artists_cache.get(artist_id, "Unknown Artist")


        if len(song_artists) > 1:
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
                command=lambda a=album: open_album_form(parent_frame, db, a)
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

    #open album form
    def open_album_form(parent_frame, db, album=None):
        album_id = album["id"] if album else None

        form = tk.Toplevel()
        form.title("Edit Album" if album else "Add Album")
        form.geometry("500x600")

        #title
        tk.Label(form, text="Album Title:").pack(pady=5)
        title_entry = tk.Entry(form, width=40)
        title_entry.pack()
        if album:
            title_entry.insert(0, album.get("title", ""))

        #year
        tk.Label(form, text="Year:").pack(pady=5)
        year_entry = tk.Entry(form)
        year_entry.pack()
        if album:
            year_entry.insert(0, album.get("year", ""))

        tk.Label(form, text="Genre:").pack(pady=5)
        genre_entry = tk.Entry(form)
        genre_entry.pack()
        if album:
            genre_entry.insert(0, album.get("genre", ""))

        # Songs section
        tk.Label(form, text="Songs in this Album:", font=("Arial", 14)).pack(pady=10)

        song_list_frame = tk.Frame(form)
        song_list_frame.pack(fill="both", expand=True)

        #change seconds to min:sec
        def format_duration(sec):
            if not sec:
                return "0:00"
            return f"{sec//60}:{sec%60:02d}"

        #refresh song list
        def refresh_song_list():
            for win in song_list_frame.winfo_children():
                win.destroy()

            count = 1
            for song in songs_cache:
                if album_id in song.get("album_ids", []):
                    row = tk.Frame(song_list_frame)
                    row.pack(fill="x", pady=2, padx=10)

                    artist_name = artists_cache.get(song.get("artist_id"), "Unknown Artist")

                    duration = format_duration(song.get("duration"))
                    tk.Label (
                        row,
                        text=f"{count}. {song.get('title', 'Untitled')} ({duration})- {artist_name}",
                        anchor="w"
                    ).pack(side="left", expand=True)

                    tk.Button(
                        row,
                        text="Remove",
                        command=lambda s_id=song["id"]: remove_song(s_id)
                    ).pack(side="right", padx=10)

                    count += 1

        #remove song
        def remove_song(song_id):
            db.collection("songs").document(song_id).update({"album_ids": firestore.ArrayRemove([album_id])})
            refresh_view()
            refresh_song_list()

        refresh_song_list()

        def add_song(song_id):
            db.collection("songs").document(song_id).update({
                "album_ids": firestore.ArrayUnion([album_id])
            })

            refresh_view()
            refresh_song_list()
            refresh_song_search()

        tk.Label(form, text="Search Songs to Add", font=("Arial", 14)).pack(pady=10)

        song_search_var = tk.StringVar()

        #entry with placeholder
        song_search_entry = tk.Entry(form, textvariable=song_search_var, width=40, fg="gray")
        song_search_entry.pack(pady=5)
        song_search_entry.insert(0, "Search song...")

        #placeholder handler
        def clear_placeholder(event):
            if song_search_entry.get() == "Search song...":
                song_search_entry.delete(0, tk.END)
                song_search_entry.config(fg="black")

        def restore_placeholder(event):
            if song_search_entry.get().strip() == "":
                song_search_entry.insert(0, "Search song...")
                song_search_entry.config(fg="gray")

        song_search_entry.bind("<FocusIn>", clear_placeholder)
        song_search_entry.bind("<FocusOut>", restore_placeholder)

        song_search_results = tk.Frame(form)
        song_search_results.pack(fill="both", expand=True)

        #debounce setup
        song_search_delay = 250
        song_search_job = None

        def on_song_search_change(*args):
            nonlocal song_search_job
            if song_search_job:
                form.after_cancel(song_search_job)
            song_search_job = form.after(song_search_delay, refresh_song_search)

        #search logic
        def refresh_song_search():
            for win in song_search_results.winfo_children():
                win.destroy()

            query = song_search_var.get().lower().strip()

            #ignore placeholder and empty input
            if query == "" or query == "search song...":
                return

            for song in songs_cache:
                #sip songs already assigned to this album
                if album_id in song.get("album_ids", []):
                    continue

                #match title
                if query in song.get("title", "").lower():
                    row = tk.Frame(song_search_results)
                    row.pack(fill="x", pady=2, padx=10)

                    artist_name = artists_cache.get(song.get("artist_id"), "Unknown Artist")
                    duration = format_duration(song.get("duration"))

                    tk.Label(
                        row,
                        text=f"{song.get('title')} ({duration}) - {artist_name}",
                        anchor="w"
                    ).pack(side="left", expand=True)

                    tk.Button(
                        row,
                        text="Add",
                        command=lambda sid=song["id"]: add_song(sid)
                    ).pack(side="right", padx=10)

        #attach debounce to variable
        song_search_var.trace_add("write", on_song_search_change)


        #save, update, attach songs to the album
        def save_album():
            title = title_entry.get().strip()
            year = int(year_entry.get()) if year_entry.get().isdigit() else None
            genre = genre_entry.get().strip()

            data = {"title": title, "year": year, "genre": genre}

            if album_id:
                db.collection("albums").document(album_id).update(data)
            else:
                db.collection("albums").add(data)

            messagebox.showinfo("Saved", "Album saved successfully.")
            form.destroy()
            refresh_view()

        tk.Button(form, text="Save Album", bg="green", fg="white", command=save_album).pack(pady=20)

    search_var.trace_add("write", lambda *args: refresh_results())
    sort_var.trace_add("write", lambda *args: refresh_results())

    refresh_results()