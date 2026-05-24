import pyatv
import sys
import asyncio
import tkinter

async def scan(loop):
    global config
    print("Discovering devices on network...")
    atvs = await pyatv.scan(loop)
    config = atvs

    if not atvs:
        print("No device found", file=sys.stderr)
        return
    
async def connect(loop, id):
    global device, atv
    if not config:
        return
    device = config[id]
    print(f"Connecting to {device.address}")
    atv = await pyatv.connect(device, loop)

async def play(loop, url):
    print(f"Playing {url}")
    await atv.stream.stream_file(url) 
    

if __name__ == "__main__":
    event_loop = asyncio.get_event_loop()
    event_loop.run_until_complete(scan(event_loop))
    event_loop.run_until_complete(connect(event_loop,0))
    event_loop.run_until_complete(play(event_loop, "http://127.0.0.1:5000/stream.mp3"))