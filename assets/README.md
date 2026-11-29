# Assets

Put the application icon here as **`app.ico`**.

- Format: Windows icon (`.ico`), ideally containing several sizes
  (16, 32, 48 and 256 px) so it looks sharp on the desktop and in the taskbar.
- A PNG can be converted online or with Pillow:
  `python -c "from PIL import Image; Image.open('logo.png').save('assets/app.ico', sizes=[(16,16),(32,32),(48,48),(256,256)])"`

The icon is used for the window, the `.exe` file, the installer and the desktop shortcut.
If `app.ico` is missing, everything still builds with the default icons.
