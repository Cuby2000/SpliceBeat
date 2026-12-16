# SpliceBeat

Turn English speech into a subtitled music video on Windows.
 
[Download SpliceBeat for Windows](https://github.com/Cuby2000/SpliceBeat/releases/latest/download/SpliceBeat.zip) · [Download the demo video](https://github.com/Cuby2000/SpliceBeat/releases/latest/download/Cups-preview.mp4)

## Quick start

Extract the ZIP, open **Start SpliceBeat.cmd**, select **Example speech.mp4** or your own video, and click **Create music video**. First setup needs internet access.


CUPS EXAMPLE
The built-in 30-second arrangement uses a synthesized beat, chords and an
approximate chorus melody. It contains no Anna Kendrick audio. For an easy
test, film yourself reading these sentences at a natural pace, twice,
with short gaps. No singing needed.

  When I'm gone, you're gonna miss me.
  You're gonna miss me by my hair.
  Oh, you're gonna miss me everywhere.

You can also select Example speech.mp4 to try a synthetic voice first.

Any speaking video works best with a varied vocabulary and little music.
The app tries exact words first, then searches similar sounds using English
pronunciations. Syllable boundaries are estimates. Sparse material can
produce unintelligible or funny results. Captions show the target words.

YOUR OWN SONG
Choose a song with vocals, including your own audio file of Cups if you
want the full version. Use an unprotected MP3, WAV, M4A, FLAC or video.
First use downloads the UVR MDX-Net Inst HQ 3 model from GitHub. The app
estimates the instrumental and transcribes the remaining voice. The new
voice comes from your video. Backing volume controls how loud the music
is relative to that voice. Lower it if the words sound buried.

Expect imperfect separation, misheard lyrics and timing or pitch errors.
Tuning follows one estimated note per word, with octave adjustments for
the speaker. Very short or unvoiced sounds may only be time-stretched.
The picture holds on a nearby frame during instrumental gaps.
The output is landscape 1280 x 720 at 25 fps with burned-in lyrics.

SETUP AND PRIVACY
Use a modern x64 CPU, preferably 16 GB RAM, and allow several GB of free
space for models and temporary video. Start with a short video. Longer
songs can take many minutes on CPU. Media is processed locally. Setup
and model downloads need internet. Models are cached for reuse.
Use recordings you have permission to remix and share.

If startup fails, check internet access and free space. If Python setup
fails, install 64-bit Python 3.12 from python.org with pip, Tcl/Tk and
the launcher enabled. For missing MSVCP or VCRUNTIME DLLs, install the
Microsoft Visual C++ 2015-2022 x64 Redistributable. Retry the launcher.
To remove the app, delete its extracted folder and %LOCALAPPDATA%\SpliceBeat.
Python is a separate installation and can be managed in Windows Settings.

Engine components include faster-whisper (Systran), Whisper (OpenAI),
UVR MDX-Net Inst HQ 3 (TRvlvr model repository), ONNX Runtime, Praat via
Parselmouth, CMUdict, SciPy, PyAV, Pillow and FFmpeg via imageio-ffmpeg.
Third-party packages and model weights retain their respective licenses.
