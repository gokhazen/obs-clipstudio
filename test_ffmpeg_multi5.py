import subprocess
import tempfile
import os

wm_text = "Orijinal: 12.05.2026\\nEdit: 13.05.2026\\nMrAnder Clip Studio"
tf = tempfile.NamedTemporaryFile(delete=False, mode='w', encoding='utf-8', suffix='.txt')
tf.write(wm_text)
tf.close()

tf_path = tf.name.replace('\\\\', '/').replace(':', '\\\\\\:') # escape colon same as fontfile
# wait, replace('\\\\') in python looks for two backslashes. It should be replace('\\', '/')
tf_path = tf.name.replace('\\', '/').replace(':', '\\\\\\:')

font_path = "C\\\\\\:/Windows/Fonts/arial.ttf"
vf = f"drawtext=fontfile={font_path}:textfile={tf_path}:fontcolor=white@0.8:fontsize=24:x=20:y=20:box=1:boxcolor=black@0.4:boxborderw=5:line_spacing=5"
cmd = ['ffmpeg', '-f', 'lavfi', '-i', 'testsrc=duration=1:size=320x240', '-vf', vf, '-y', 'out_multi5.mp4']
result = subprocess.run(cmd, capture_output=True, text=True)
print("Test Tempfile 5:", result.stderr[-300:])
os.unlink(tf.name)
