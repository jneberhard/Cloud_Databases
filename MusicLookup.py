import tkinter as tk

root = tk.Tk()
root.title("Music Lovers")
root.geometry("800x600")
root.configure(bg="light blue")


label1 = tk.Label(root, text="Hello Music Lovers", font=("Arial", 24))
label1.pack(pady=20)

label2 = tk.Label(
    root,
    text="This is your place to explore music, albums, songs and artists.",
    font=("Arial", 14),
    wraplength=400,
    justify="center"
    )
label2.pack(pady=10)

root.mainloop()