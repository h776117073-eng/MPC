# Pip & Pals Playtime — First Short

**Episode:** Farmyard Freeze Dance!  
**Audience:** Preschool, approximately ages 3–5  
**Language:** English  
**Format:** YouTube Shorts, vertical 9:16  
**Export:** H.264 MP4, 1080×1920, 30 fps, AAC stereo, approximately 31 seconds

## Characters
- **Pip:** orange fox cub, green/mint overalls, yellow scarf.
- **Daisy:** friendly black-and-white spotted calf.
- **Pogo:** cheerful pink piglet.
- **Ducky:** supporting yellow duckling for the duck-waddle prompt.

## Episode beats
| Beat | On-screen prompt | Spoken line |
|---|---|---|
| 0–4s | Farmyard Freeze Dance! | Come dance with Pip and Pals! |
| 4–8s | Stomp like a cow! | Stomp like a cow! |
| 8–13s | Wiggle like a pig! | Wiggle like a pig! |
| 13–17s | Waddle like a duck! | Waddle like a duck! |
| 17–21s | Dance, dance, dance! | Dance, dance, dance! |
| 21–25s | Ready… Freeze! | Freeze! |
| 25–29s | Can you freeze? | Can you freeze? |
| 29–31s | You did it! | You did it! |

## Production method and limitations
Original still illustrations were generated, then assembled locally with Pillow, NumPy, eSpeak and FFmpeg. The edit uses slow Ken Burns camera motion, readable text overlays, beat-matched hard cuts, an original procedurally synthesised instrumental and an offline English voice track.

This is a visual prototype, **not full character animation**. Characters do not independently perform continuous 3D body animation. The local eSpeak voice is a temporary synthetic placeholder and must be replaced with a natural, child-friendly licensed voice before publication. The scene images have small character-design variations; lock the character sheet before making a longer series.

No Google AI Studio/Gemini API, Runway, or Canva video-generation request was made. No GitHub Actions workflow was triggered. The existing MPC dubbing source files were not modified.

## Local reproduction
Requirements: Python 3.10+, FFmpeg with H.264/AAC, eSpeak, Noto Sans Black font, Pillow and NumPy.

Place these generated files in the assets directory beside the renderer:
- character_reference.png
- farm_poster_a.png
- farm_poster_b.png
- farm_poster_c.png

Install and run:

    python -m pip install Pillow numpy
    python render_first_video.py

The renderer writes Farmyard_Freeze_Dance.mp4, thumbnail.png, captions.srt and render_metadata.json. Existing scene, segment and voice files are reused where present to make reruns resumable.
