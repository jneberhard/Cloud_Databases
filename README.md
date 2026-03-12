# Overview

{Important! Do not say in this section that this is college assignment. Talk about what you are trying to accomplish as a software engineer to further your learning.}

{Provide a description of the software that you wrote and how it integrates with a Cloud Database. Describe how to use your program.}
For the music lover that want's to catalog their own albums. With the software you can see what albums you have, the artists on all the albums and the songs on the albums.

{Describe your purpose for writing this software.}
The purpose of this software is to show the relationship between 'containers' in a Google datastore database and how they can be called to show you information.
You can input artists, songs, or albums and tie them to each other on the search or view. Using the search functions, you can find what songs are on a album, what songs an artist has done, or what artists have sang a particular song.

{Provide a link to your YouTube demonstration. It should be a 4-5 minute demo of the software running, a walkthrough of the code, and a view of the cloud database.}

[Software Demo Video](http://youtube.link.goes.here)

# Cloud Database

{Describe the cloud database you are using.}
I am using the Google Firebase Firestore database. The database has 3 containers - albums, artists, and songs.


{Describe the structure of the database that you created.}
Albums: id, artist_id, genre, title, year
Artists: country, name, year
Songs: album_ids, artist_id, duration, title

# Development Environment

{Describe the tools that you used to develop the software}

Used python to write the code
Used tkinter to help with the graphics and screen
Used PIL (python Imaging Library) to add image processing capabilities

# Useful Websites

{Make a list of websites that you found helpful in this project}

- [Web Site Name](https://docs.cloud.google.com/python/docs/reference/firestore/latest) -- firestore reference
- [Web Site Name](https://docs.python.org/3/library/venv.html)  --venv reference
- [Web Site Name](https://www.pythonguis.com/tutorials/create-buttons-in-tkinter/) -- create button on tkinter
- [Web Site Name](https://www.geeksforgeeks.org/python/python-add-image-on-a-tkinter-button/)  --Add an image on tkinter
- [Web Site Name](https://www.youtube.com/watch?v=0WafQCaok6g)  --creating a scroll bar in tkinter
- [Web Site Name](https://www.geeksforgeeks.org/python/search-string-in-text-using-python-tkinter/) -- search python and tkinter
- [Web Site Name](https://docs.python.org/3/howto/sorting.html) -- sorting in python


# Future Work

{Make a list of things that you need to fix, improve, and add in the future.}

- Item 1
- Item 2
- Item 3