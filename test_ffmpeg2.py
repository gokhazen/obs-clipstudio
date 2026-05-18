import subprocess

vf = f"drawtext=font='Arial':text='Test'"
cmd = ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240', '-vf', vf, '-y', 'out4.mp4']
result = subprocess.run(cmd, capture_output=True, text=True)
print("Test 4 (font=Arial):", result.stderr[-200:])

vf5 = "drawtext=fontfile=C\\\\\\:/Windows/Fonts/arial.ttf:text='Test'"
cmd5 = ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240', '-vf', vf5, '-y', 'out5.mp4']
result5 = subprocess.run(cmd5, capture_output=True, text=True)
print("Test 5:", result5.stderr[-200:])
