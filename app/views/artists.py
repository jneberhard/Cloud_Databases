import tkinter as tk
from tkinter import messagebox

#build artist screen in tkinter - clear current view, adds title, add artist button and create search box
def get_artist_view(parent_frame, db):
    for widget in parent_frame.winfo_children():
        widget.destroy()

    tk.Label(
        parent_frame,
        text="Artists",
        font=("arial", 24),
        bg="light blue"
    ).pack(pady=10)
    tk.Button(parent_frame, text="+ Add New Artist", command=lambda: open_artist_form(), bg="white").pack(pady=10)

    search_var = tk.StringVar()

    tk.Label(parent_frame, text="Search Artists:", bg="light blue").pack()

    search_entry = tk.Entry(parent_frame, textvariable=search_var, width=30, fg="gray")
    search_entry.pack(pady=5)
    search_entry.insert(0, "Search...")

    #clear placeholder text
    def clear_search_placeholder(event):
        if search_entry.get() == "Search...":
            search_entry.delete(0, tk.END)
            search_entry.config(fg="black")

    #restore placeholder text
    def restore_search_placeholder(event):
        if search_entry.get().strip() == "":
            search_entry.insert(0, "Search...")
            search_entry.config(fg="gray")

    search_entry.bind("<FocusIn>", clear_search_placeholder)
    search_entry.bind("<FocusOut>", restore_search_placeholder)

    results_frame = tk.Frame(parent_frame, bg="light blue")
    results_frame.pack(fill="both", expand=True)

    #create local cache to avoid multiple db calls when searching
    artist_cache = []
    def load_artists():
        nonlocal artist_cache
        artist_cache = []
        for doc in db.collection("artists"). stream():
            artist = doc.to_dict()
            artist['id'] = doc.id
            artist_cache.append(artist)

        #list alphabetically
        artist_cache.sort(key=lambda a: a.get("name", "").lower())

    load_artists()

    # artist form - open popup where user can add new artist or edit an exiting artist - scrollable as well
    def open_artist_form(artist_id=None, current_data=None):
        form_win = tk.Toplevel()
        form_win.title("Edit Artist" if artist_id else "Add New Artist")
        form_win.geometry("550x500")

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

        tk.Label(form_frame, text="Artist Name:").pack(pady=5)
        name_entry = tk.Entry(form_frame)
        name_entry.pack()
        if current_data:
            name_entry.insert(0, current_data.get("name", ""))

        tk.Label(form_frame, text="Country:").pack(pady=5)
        country_entry = tk.Entry(form_frame)
        country_entry.pack()
        if current_data:
            country_entry.insert(0, current_data.get('country', ''))

        tk.Label(form_frame, text="Year:").pack(pady=5)
        year_entry = tk.Entry(form_frame)
        year_entry.pack()
        if current_data:
            year_entry.insert(0, current_data.get('year', ''))

        # song by this artist
        tk.Label(form_frame, text="Songs by this Artist:", font=("Arial", 14)).pack(pady=10)

        songs_frame = tk.Frame(form_frame)
        songs_frame.pack(fill="both", expand=True)

        #load and display all songs that belong to the artist - includes duration and albums
        def refresh_artist_songs():
            for w in songs_frame.winfo_children():
                w.destroy()

            # If artist doesn't exist yet (new artist), show message
            if not artist_id:
                tk.Label(songs_frame, text="(Save artist first to view songs)", fg="gray").pack()
                return

            # Load songs for this artist
            songs = []
            for doc in db.collection("songs").stream():
                song = doc.to_dict()
                song["id"] = doc.id
                if song.get("artist_id") == artist_id:
                    songs.append(song)

            # Load albums for album names
            albums = {}
            for doc in db.collection("albums").stream():
                alb = doc.to_dict()
                alb["id"] = doc.id
                albums[alb["id"]] = alb.get("title", "Untitled Album")

            # Format duration
            def fmt(sec):
                if not sec:
                    return "0:00"
                return f"{sec//60}:{sec%60:02d}"

            if not songs:
                tk.Label(songs_frame, text="No songs found for this artist.", fg="gray").pack()
                return

            count = 1
            for song in songs:
                row = tk.Frame(songs_frame)
                row.pack(fill="x", pady=2, padx=10)

                # Album list
                album_titles = [
                    albums.get(aid, "Unknown Album")
                    for aid in song.get("album_ids", [])
                ]
                album_text = ", ".join(album_titles) if album_titles else "No Albums"

                tk.Label(
                    row,
                    text=f"{count}. {song.get('title','Untitled')} ({fmt(song.get('duration'))}) – {album_text}",
                    anchor="w"
                ).pack(side="left", expand=True)

                count += 1

        refresh_artist_songs()

        # save function for create or update
        def save_data():
            data = {
                "name": name_entry.get(),
                "country": country_entry.get(),
                "year": int(year_entry.get()) if year_entry.get().isdigit() else 0
            }
            if artist_id:
                db.collection("artists").document(artist_id).update(data)
            else:
                db.collection("artists").add(data)
            form_win.destroy()
            get_artist_view(parent_frame, db)

        tk.Button(form_frame, text="Save", command=save_data, bg="green", fg="white").pack(pady=20)
    # Delete function - delete an artist
    def delete_artist(artist_id):
        if messagebox.askyesno("Confirm", "Delete this artist?"):
            db.collection("artists").document(artist_id).delete()
            refresh_results()

    # Refresh function - refreshed the artist list
    def refresh_results(*args):
        for widget in results_frame.winfo_children():
            widget.destroy()

        search_text = search_var.get().lower()
        if search_text == "search...":
            search_text = ""

        count = 0

        for artist in artist_cache:
            if search_text in artist.get("name", "").lower():
                row = tk.Frame(results_frame, bg="light blue")
                row.pack(fill="x", padx=50, pady=5)

                tk.Label(row, text=f"{artist.get('name','Unnamed')} ({artist.get('year','N/A')})",
                font=("Arial",14), bg="light blue", anchor="w").pack(side="left", expand=True)

                tk.Button(
                    row,
                    text="View/Edit",
                    command=lambda a=artist: open_artist_form(a["id"], a)
                ).pack(side="left", padx=5)

                tk.Button(
                    row,
                    text="Delete",
                    fg="red",
                    command=lambda a_id=artist["id"]: delete_artist(a_id)
                ).pack(side="left")

                count += 1
                #only show 5 artists
                if count >= 5:
                    break

    # Live Search
    search_delay = 300  # milliseconds
    search_job = None
    def on_search_change(*args):
        nonlocal search_job
        if search_job:
            parent_frame.after_cancel(search_job)
        search_job = parent_frame.after(search_delay, refresh_results)

    search_var.trace_add("write", on_search_change)

    refresh_results()