import pyatv
import sys
import signal
import os
import asyncio
import tkinter as tk
from tkinter import ttk
from tkinter.messagebox import showinfo
import pywinstyles
import customtkinter as ctk
from ctypes import windll
import audio
import subprocess
from multiprocessing import Process, freeze_support
import time

windll.shcore.SetProcessDpiAwareness(1)
playing = False
connection = False


async def scan(loop):
    global config, names
    print("Discovering devices on network...")
    showinfo(title="Scanning", message="Scanning for devices...")
    atvs = await pyatv.scan(loop)
    config = atvs

    names = []
    n=1
    for i in config:
        names.append( str(n) + ". " + str(i.name) + ", " + str(i.device_info))
        n +=1

    if not names:
        showinfo(title="No device found", message="No device was found on the same network.")
    else:
        showinfo(title="List of devices found", message='\n'.join(names))

    if not atvs:
        print("No device found", file=sys.stderr)
        return
    


def connect():
    global device, atv, names, connection, rootcon, selected_device

    rootcon = ctk.CTk()
    rootcon.geometry('400x200')
    rootcon.resizable(False, False)
    rootcon.title('Connect to a device')
    pywinstyles.apply_style(rootcon, style="acrylic")

    selected_id = ctk.StringVar(rootcon)
    def deviceselect(event):
        global selected_device, names
        names = [x[3:] for x in names]
        selected_device = names.index(selected_id.get())
        print(selected_device)

    device_cb = ctk.CTkComboBox(rootcon, variable=selected_id, command=deviceselect)

    device_cb.configure(values=[str(x.name) + ', ' + str(x.device_info) for x in config])
    device_cb['state'] = 'readonly'

    
    label = ctk.CTkLabel(rootcon,text="Please select a device to connect to:")
    confirmbutton = ctk.CTkButton(rootcon, text="Confirm", command=buttonconnect)
    label.pack(fill=ctk.X, padx=5, pady=5)
    device_cb.pack(fill=ctk.X, padx=5, pady=5)
    confirmbutton.pack(padx=5,pady=5)

    if connection:
        rootcon.destroy()
        rootcon.quit()
    rootcon.mainloop()


async def confirmcon(loop):
    global atv, selected_device, connection, rootcon, device
    if not config:
        return
    device = config[selected_device]
    print(f"Connecting to {device.name}")
    atv = await pyatv.connect(device, loop)
    showinfo(title="Success", message=f"Connected to {device.name}")
    connection = True
    rootcon.destroy()
    print(f'Connected to {device.name}')

async def play(loop, url):
    global device, atv, playing
    print(f"Playing {url}")
    await atv.stream.stream_file(url)


def buttonscan():
    event_loop = asyncio.get_event_loop()
    event_loop.run_until_complete(scan(event_loop))

def buttonconnect():
    event_loop = asyncio.get_event_loop()
    event_loop.run_until_complete(confirmcon(event_loop))

def buttonplay():
    global playing, root
    playing=True
    root.destroy()
    event_loop = asyncio.get_event_loop()
    event_loop.run_until_complete(play(event_loop, "http://127.0.0.1:5000/stream.mp3"))

def disconnect():
    parent_pid = os.getppid()
    subprocess.call(['taskkill', '/F', '/T', '/PID', str(parent_pid)])

def window():
    global root
    root = ctk.CTk()
    root.geometry('300x200')
    root.resizable(False, False)
    root.title("AirplaytoWin")
    pywinstyles.apply_style(root, style="acrylic")

    connectbutton = ctk.CTkButton(root, text="Connect", command=connect)
    scanbutton = ctk.CTkButton(root, text="Scan", command=buttonscan)
    playbutton = ctk.CTkButton(root, text="Play", command=buttonplay)

    scanbutton.pack(padx=5, pady=5)
    connectbutton.pack(padx=5, pady=5)
    playbutton.pack(padx=5, pady=5)


    root.mainloop()

def streamstart():
    subprocess.call(['python', 'audio.py'])

def controls():
    rootcontrol = ctk.CTk()
    rootcontrol.geometry('200x100')
    rootcontrol.resizable(False, False)
    rootcontrol.title('Control')
    pywinstyles.apply_style(rootcontrol, style="acrylic")

    disconbutton = ctk.CTkButton(rootcontrol, text="Disconnect", command=disconnect)
    disconbutton.pack(padx=5, pady=5)

    rootcontrol.mainloop()

p1=Process(target=window)
p2=Process(target=streamstart)
p3=Process(target=controls)

if __name__=='__main__':
    freeze_support()
    p1.start()
    p2.start()
    p3.start()

