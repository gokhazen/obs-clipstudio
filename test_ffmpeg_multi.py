import subprocess

font_path = "C\\\\\\:/Windows/Fonts/arial.ttf"
text = "Original Date: 12.05.2026\\nEdit Date: 13.05.2026\\nMrAnder Clip Studio"
vf = f"drawtext=fontfile={font_path}:text='{text}':fontcolor=white@0.8:fontsize=24:x=20:y=20:box=1:boxcolor=black@0.4:boxborderw=5"
cmd = ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240', '-vf', vf, '-y', 'out_multi.mp4']
result = subprocess.run(cmd, capture_output=True, text=True)
print("Test Multi-line:", result.stderr[-300:])
