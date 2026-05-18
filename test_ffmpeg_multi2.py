import subprocess

with open('watermark.txt', 'w', encoding='utf-8') as f:
    f.write("Orijinal: 12.05.2026\\nEdit: 13.05.2026\\nMrAnder Clip Studio")

font_path = "C\\\\\\:/Windows/Fonts/arial.ttf"
vf = f"drawtext=fontfile={font_path}:textfile='watermark.txt':fontcolor=white@0.8:fontsize=24:x=20:y=20:box=1:boxcolor=black@0.4:boxborderw=5:line_spacing=5"
cmd = ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240', '-vf', vf, '-y', 'out_multi2.mp4']
result = subprocess.run(cmd, capture_output=True, text=True)
print("Test Textfile:", result.stderr[-300:])
