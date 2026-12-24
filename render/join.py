import glob, json, os, subprocess
R = json.load(open('render/request.json')); os.makedirs('res'); F = sorted(glob.glob('all/*.png')); print(len(F), 'frames')
if R['mode'] == 'preview':
    for f in F: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f, '-q:v', '3', 'res/' + os.path.basename(f)[:-3] + 'jpg'], check=True)
else:
    n = [int(os.path.basename(f)[:-4]) for f in F]; miss = sorted(set(range(n[0], n[-1] + 1)) - set(n)); json.dump({'first': n[0], 'last': n[-1], 'missing': miss}, open('res/info.json', 'w')); print('missing', miss)
    open('l.txt', 'w').write(''.join(f"file '{os.path.abspath(f)}'\nduration {1/30}\n" for f in F))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-r', '30', '-f', 'concat', '-safe', '0', '-i', 'l.txt', '-r', '30', '-c:v', 'libx264', '-crf', '12', '-preset', 'slow', '-pix_fmt', 'yuv420p', 'res/clean.mp4'], check=True)
    print(os.path.getsize('res/clean.mp4') / 1e6, 'MB')
