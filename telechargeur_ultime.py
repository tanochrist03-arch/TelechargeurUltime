import tkinter as tk
from tkinter import filedialog, scrolledtext
import os
import requests
from pytube import YouTube
from TikTokApi import TikTokApi
import instaloader
from concurrent.futures import ThreadPoolExecutor
import threading
import ttkbootstrap as tb
from ttkbootstrap.constants import *

# -------- Fonctions de téléchargement --------

def telecharger_fichier(url, dossier, progress_callback=None):
    try:
        local_filename = url.split("/")[-1] or "fichier_telecharge"
        chemin = os.path.join(dossier, local_filename)
        response = requests.get(url, stream=True)
        response.raise_for_status()
        total = int(response.headers.get('content-length', 0))
        with open(chemin, 'wb') as f:
            downloaded = 0
            for chunk in response.iter_content(chunk_size=1024):
                f.write(chunk)
                downloaded += len(chunk)
                if progress_callback:
                    progress_callback(downloaded / total * 100)
        return f"Fichier téléchargé : {local_filename}"
    except Exception as e:
        return f"Erreur : {e}"

def telecharger_video_youtube(url, dossier, progress_callback=None):
    try:
        yt = YouTube(url)
        video = yt.streams.get_highest_resolution()
        video.download(output_path=dossier)
        if progress_callback:
            progress_callback(100)
        return f"Vidéo téléchargée : {yt.title}"
    except Exception as e:
        return f"Erreur : {e}"

def telecharger_tiktok(url, dossier, progress_callback=None):
    try:
        with TikTokApi() as api:
            video = api.video(url=url)
            chemin = os.path.join(dossier, "tiktok.mp4")
            with open(chemin, "wb") as f:
                f.write(video.bytes())
        if progress_callback:
            progress_callback(100)
        return "Vidéo TikTok téléchargée !"
    except Exception as e:
        return f"Erreur TikTok : {e}"

def telecharger_instagram(url, dossier, progress_callback=None):
    try:
        L = instaloader.Instaloader(download_video_thumbnails=False, download_geotags=False, save_metadata=False)
        shortcode = url.rstrip("/").split("/")[-1]
        L.download_post(instaloader.Post.from_shortcode(L.context, shortcode), target=dossier)
        if progress_callback:
            progress_callback(100)
        return "Vidéo Instagram téléchargée !"
    except Exception as e:
        return f"Erreur Instagram : {e}"

# -------- Téléchargement multi-thread --------
def telecharger_url(url, type_fichier, dossier, progress_var, index, label):
    def set_progress(p):
        progress_var[index].set(p)
    if type_fichier == "Fichier":
        msg = telecharger_fichier(url, dossier, set_progress)
    elif type_fichier == "YouTube":
        msg = telecharger_video_youtube(url, dossier, set_progress)
    elif type_fichier == "TikTok":
        msg = telecharger_tiktok(url, dossier, set_progress)
    elif type_fichier == "Instagram":
        msg = telecharger_instagram(url, dossier, set_progress)
    else:
        msg = "Type de téléchargement invalide."

    # Mise à jour interface
    messages_text.config(state='normal')
    messages_text.insert(tk.END, msg + "\n")
    messages_text.see(tk.END)
    messages_text.config(state='disabled')
    label.config(text=msg)

def demarrer_telechargement_thread():
    threading.Thread(target=demarrer_telechargement).start()

def demarrer_telechargement():
    urls = url_text.get("1.0", tk.END).strip().split("\n")
    dossier = chemin_entry.get()
    type_fichier = type_var.get()

    if not urls or not dossier:
        tb.messagebox.show_warning("Attention", "Veuillez remplir tous les champs !")
        return

    messages_text.config(state='normal')
    messages_text.delete("1.0", tk.END)
    messages_text.config(state='disabled')

    # Création des barres de progression pour chaque URL
    for widget in progress_frame.winfo_children():
        widget.destroy()
    global progress_var
    progress_var = []

    for i, url in enumerate(urls):
        lbl = tb.Label(progress_frame, text=f"Fichier {i+1}", bootstyle="info-inverse")
        lbl.pack(pady=2)
        pb_var = tk.DoubleVar()
        pb = tb.Progressbar(progress_frame, variable=pb_var, maximum=100, length=650, bootstyle="success")
        pb.pack(pady=2)
        progress_var.append(pb_var)

        # Lancement du téléchargement dans le thread
        executor.submit(telecharger_url, url.strip(), type_fichier, dossier, progress_var, i, lbl)

# -------- Création de la fenêtre ultra-pro --------
root = tb.Window(themename="darkly")
root.title("Téléchargeur Ultra-Pro")
root.geometry("800x650")

# URL
tb.Label(root, text="Lien(s) URL (1 par ligne) :", bootstyle="inverse-primary").pack(pady=5)
url_text = scrolledtext.ScrolledText(root, width=95, height=6, bg="#3b3b3b", fg="white", insertbackground="white")
url_text.pack()

# Dossier
frame_chemin = tb.Frame(root)
frame_chemin.pack(pady=5)
tb.Label(frame_chemin, text="Dossier de destination :").pack(side=tk.LEFT)
chemin_entry = tb.Entry(frame_chemin, width=60)
chemin_entry.pack(side=tk.LEFT, padx=5)
tb.Button(frame_chemin, text="Parcourir", command=lambda: chemin_entry.insert(0, filedialog.askdirectory()), bootstyle="primary").pack(side=tk.LEFT)

# Type
tb.Label(root, text="Type de téléchargement :", bootstyle="inverse-primary").pack(pady=5)
type_var = tk.StringVar(value="Fichier")
type_options = tb.Combobox(root, textvariable=type_var, values=["Fichier", "YouTube", "TikTok", "Instagram"], state="readonly")
type_options.pack()

# Bouton Télécharger
tb.Button(root, text="Démarrer le téléchargement", command=demarrer_telechargement_thread, bootstyle="success", width=30).pack(pady=10)

# Frame pour les barres de progression
progress_frame = tb.Frame(root)
progress_frame.pack(pady=10)

# Messages
tb.Label(root, text="Messages :", bootstyle="inverse-primary").pack()
messages_text = scrolledtext.ScrolledText(root, width=95, height=12, state='disabled', bg="#3b3b3b", fg="white", insertbackground="white")
messages_text.pack()

# Executor pour téléchargements simultanés
executor = ThreadPoolExecutor(max_workers=4)

root.mainloop()
