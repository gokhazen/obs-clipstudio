import subprocess
import os

font_path = "C\\\\:/Windows/Fonts/arial.ttf"
vf1 = f"drawtext=fontfile='{font_path}':text='Test'"
cmd1 = ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240', '-vf', vf1, '-y', 'out1.mp4']
result1 = subprocess.run(cmd1, capture_output=True, text=True)
print("Test 1:", result1.stderr[-200:])

font_path2 = "C:/Windows/Fonts/arial.ttf"
vf2 = f"drawtext=fontfile='{font_path2}':text='Test'"
cmd2 = ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240', '-vf', vf2, '-y', 'out2.mp4']
result2 = subprocess.run(cmd2, capture_output=True, text=True)
print("Test 2:", result2.stderr[-200:])

font_path3 = "C\\\\\\:/Windows/Fonts/arial.ttf"
vf3 = f"drawtext=fontfile={font_path3}:text='Test'"
cmd3 = ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240', '-vf', vf3, '-y', 'out3.mp4']
result3 = subprocess.run(cmd3, capture_output=True, text=True)
print("Test 3:", result3.stderr[-200:])
