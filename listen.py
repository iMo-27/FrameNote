import sys
from pathlib import Path
from faster_whisper import WhisperModel
m=WhisperModel(str(Path(__file__).parent/'model'),device='cpu',compute_type='int8',cpu_threads=6)
for p in m.transcribe(sys.argv[1],beam_size=1,condition_on_previous_text=False)[0]:
 print('[%02d:%02d]'%(p.start//60,p.start%60),p.text.strip())
