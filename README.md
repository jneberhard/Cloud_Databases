# Music Lovers

Music Lovers is a responsive web catalog for albums, artists, and songs. It uses Flask for the web/API layer and Google Firebase Firestore for storage, and is ready to deploy as a Vercel Python application.

## Run locally

1. Create and activate a virtual environment.
2. Install the dependencies: `pip install -r requirements.txt`.
3. Keep your Firebase key at `credentials/serviceAccountKey.json` (this path is ignored by Git), or copy `.env.example` to `.env` and provide the full service-account JSON in `FIREBASE_SERVICE_ACCOUNT`.
4. Run `flask --app server run --debug` and open `http://127.0.0.1:5000`.

## Deploy to Vercel

1. Import this repository into Vercel.
2. In **Project Settings > Environment Variables**, create `FIREBASE_SERVICE_ACCOUNT` and paste the complete contents of your Firebase service-account JSON file as the value.
3. Optionally set `FIRESTORE_DATABASE` if the database ID is not `default`.
4. Deploy. Vercel loads the Flask application through the root `index.py` entry point and installs `requirements.txt` automatically.

Never commit the service-account JSON. The `credentials/` directory and local `.env` files are excluded by `.gitignore`.

## Features

- Browse and search albums, artists, and songs.
- Add, edit, and remove catalog entries.
- Keep album track lists and song album relationships synchronized.
- Responsive layout for desktop and mobile browsers.
- Custom SVG favicon in `public/favicon.svg`.


## Firestore collections

- `albums`: `genre`, `title`, `tracklist [{order, song_id}]`, `year`
- `artists`: `country`, `name`, `year`
- `songs`: `album_ids`, `artist_id`, `duration`, `title`

The original Tkinter source remains under `app/` for reference. The deployed website enters through `index.py`, with the Flask application in `server.py` and browser assets in `public/`.

[Original software demo](https://youtu.be/F2uCGw2R2Oo)

## Owner editing

The deployed catalog is public read-only by default. Generate a random token using `python -c "import secrets; print(secrets.token_urlsafe(32))"` and save it privately. In Vercel, open Project Settings > Environment Variables, set a server-only `CATALOG_EDITOR_TOKEN` of at least 32 characters for the intended environment, then redeploy to enable the owner-only edit button. Never include the token in a client bundle or Git. The button keeps the token only in browser memory until editing is locked or the page is closed.
