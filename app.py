import tkinter as tk
from tkinter import filedialog as dialog, messagebox
from pathlib import Path
import os, threading, queue, traceback, math
os.environ['HF_HUB_DISABLE_XET']='1'
os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
os.environ['HF_HUB_DOWNLOAD_TIMEOUT']='90'
if os.name=='nt':
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)

bg='#121218'
card='#22222e'
text='#fbfaff'
muted='#b3b1c6'
lime='#c6ff61'
purple='#b69aff'
root=tk.Tk()
root.title('SpliceBeat   /   Speech to song')
root.configure(bg=bg)
root.resizable(True,False)
root.columnconfigure(0,weight=1)
body=tk.Frame(root,bg=bg,padx=32,pady=24)
body.grid(sticky='ew')
body.columnconfigure(0,weight=1)
def label(parent,value,size=11,color=text,bold=False,**kw):
    return tk.Label(parent,text=value,font=('Segoe UI',size,'bold' if bold else 'normal'),bg=parent['bg'],fg=color,anchor='w',**kw)
controls=[]
def button(parent,value,cmd,color=card,fg=text):
    b=tk.Button(parent,text=value,command=cmd,font=('Segoe UI',11,'bold'),bg=color,fg=fg,activebackground=purple,activeforeground=bg,bd=0,relief='flat',cursor='hand2',padx=16,pady=10,highlightthickness=0)
    controls.append(b)
    return b
head=tk.Frame(body,bg=bg)
head.grid(sticky='ew')
label(head,'SpliceBeat',26,lime,True).pack(side='left')
wave=tk.Canvas(head,width=210,height=48,bg=bg,highlightthickness=0)
wave.pack(side='right')
for i in range(42):
    h=3+abs(math.sin(i*.43)*math.cos(i*.13))*20
    wave.create_line(5*i,24-h,5*i,24+h,width=3,fill=purple if i<26 else lime)
label(body,'Turn spoken words into a music video.',12,muted).grid(sticky='w',pady=(0,18))
label(body,'01    SOURCE VIDEO',10,purple,True).grid(sticky='w')
video=song=None
def choose_video():
    global video
    path=dialog.askopenfilename(title='Choose video with English speech',filetypes=[('Video','*.mp4 *.mov *.mkv *.webm *.avi *.m4v'),('All','*.*')])
    if path:
        video=path
        source.config(text='Change video    /    '+Path(path).name[:44])
        status.config(text='Ready to remix')
source=button(body,'+    Choose a video with speech',choose_video)
source.grid(sticky='ew',pady=(7,18))
label(body,'02    SONG',10,purple,True).grid(sticky='w')
row=tk.Frame(body,bg=bg)
row.grid(sticky='ew',pady=(7,4))
row.columnconfigure((0,1),weight=1,uniform='m')
def select(path=None):
    global song
    song=path
    demo.config(fg=lime if not path else muted)
    custom.config(fg=lime if path else muted)
    track.config(text=('Separate vocals   /   '+Path(path).name[:45]) if path else 'When I’m Gone   •   30 sec   •   Recreated backing and melody')
def choose_song():
    path=dialog.askopenfilename(title='Choose a song with English vocals',filetypes=[('Music','*.mp3 *.wav *.m4a *.flac *.ogg *.mp4 *.aac'),('All','*.*')])
    if path: select(path)
demo=button(row,'Cups   /   Chorus',select)
demo.grid(row=0,column=0,sticky='ew',padx=(0,4))
custom=button(row,'+    Choose a song',choose_song)
custom.grid(row=0,column=1,sticky='ew',padx=(4,0))
track=label(body,'',10,muted)
track.grid(sticky='w')
select()
options=tk.Frame(body,bg=bg)
options.grid(sticky='ew',pady=(14,16))
label(options,'Backing volume',10,text,True).pack(side='left')
vol=tk.Scale(options,from_=0,to=150,bg=bg,fg=lime,troughcolor=card,highlightthickness=0,bd=0,orient='horizontal',length=155,showvalue=False,activebackground=purple)
vol.set(82)
vol.pack(side='left',padx=12)
controls.append(vol)
label(options,'720p   /   MP4   /   Lyrics on',10,muted).pack(side='right')
events=queue.Queue()
busy=False
def run():
    global busy
    if not video:
        choose_video()
        if not video: return
    path=dialog.asksaveasfilename(title='Save remix',initialfile=Path(video).stem+' - Remix.mp4',defaultextension='.mp4',filetypes=[('Video','*.mp4')])
    if not path: return
    if Path(path).resolve() in [Path(p).resolve() for p in [video,song] if p] or Path(path).suffix.lower()!='.mp4':
        messagebox.showerror('Choose another file','Use a new MP4 filename.')
        return
    if Path(path).with_suffix('.json').exists() and not messagebox.askyesno('Cut list','Replace the existing JSON cut list with the same name?'): return
    busy=True
    gain=vol.get()/100
    for b in controls: b.config(state='disabled')
    play.grid_remove()
    status.config(text='Starting audio engine…')
    bar.coords(fill,0,0,0,5)
    def worker():
        try:
            import engine
            engine.create(video,song,path,lambda n,msg:events.put((n,msg)),balance=gain)
            events.put(('done',path))
        except Exception as error:
            traceback.print_exc()
            events.put(('error',str(error) or type(error).__name__))
    threading.Thread(target=worker,daemon=True).start()
button(body,'Create music video    →',run,lime,bg).grid(sticky='ew',ipady=3)
bar=tk.Canvas(body,height=5,bg=card,highlightthickness=0)
bar.grid(sticky='ew',pady=(18,7))
fill=bar.create_rectangle(0,0,0,5,fill=lime,outline='')
status=label(body,'Local processing   •   Internet needed for first setup',10,muted)
status.grid(sticky='w')
play=button(body,'Play exported video',lambda:None)
play.grid(sticky='ew',pady=(8,0))
play.grid_remove()
def poll():
    global busy
    while not events.empty():
        n,msg=events.get()
        if isinstance(n,int):
            status.config(text=msg[:75])
            bar.coords(fill,0,0,n*bar.winfo_width()/100,5)
        else:
            busy=False
            for b in controls: b.config(state='normal')
            if n=='error':
                status.config(text='Export stopped')
                messagebox.showerror('SpliceBeat',msg[:750])
            else:
                play.config(command=lambda p=msg:os.startfile(p))
                play.grid()
    root.after(120,poll)
root.protocol('WM_DELETE_WINDOW',lambda:root.destroy() if not busy or messagebox.askyesno('Quit','Stop processing and quit?') else None)
poll()
root.mainloop()
