"""Frame-exact scene assembly (30 Nov, after the 25/24 fps conversion duplicated frames and broke the matched joins).
Takes are read frame by frame, every frame is written once at 25 fps (no fps filter, no duplicates or drops),
each join is matched on the exact frames that meet (background-only affine + Lab color, eased out over the incoming take),
and face sharpness per take is pulled to one target (soft blur or unsharp, constant per take, measured on the head band).
Usage: assemble.py out.mp4 TARGET_SHARP take1.mp4:n1 take2.mp4:n2 ...   (n = frames to use from the start of each take)"""
import sys, subprocess, cv2, numpy as np
out, target = sys.argv[1], float(sys.argv[2]); specs = [(s.split(':')[0], int(s.split(':')[1])) for s in sys.argv[3:]]
HEAD = (350, 120, 1400, 620)  # head band of the waist-up two-shot
def frames(path, n):
    c = cv2.VideoCapture(path); fs = []
    while len(fs) < n:
        ok, f = c.read()
        if not ok: break
        if f.shape[1] != 1920 or f.shape[0] != 1080: f = cv2.resize(f, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)
        fs.append(f)
    return fs
def sharp(f):
    x0, y0, x1, y1 = HEAD; return cv2.Laplacian(cv2.cvtColor(f[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY), cv2.CV_64F).var()
def bgmask(g):
    H, W = g.shape; m = np.full(g.shape, 255, np.uint8); m[int(H * 0.15):, int(W * 0.13):int(W * 0.83)] = 0; return m
def affine(a, b):
    ga, gb = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
    p = cv2.goodFeaturesToTrack(ga, 1000, 0.01, 8, mask=bgmask(ga)); q, st, _ = cv2.calcOpticalFlowPyrLK(ga, gb, p, None)
    M, _ = cv2.estimateAffinePartial2D(p[st == 1], q[st == 1], method=cv2.RANSAC, ransacReprojThreshold=1.5); return M
def lab_stats(f):
    x0, y0, x1, y1 = HEAD; return cv2.cvtColor(f[y0:y1, x0:x1], cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32).mean(0)
def set_sharp(f, s_from, s_to):
    if s_to < s_from * 0.97:
        lo, hi = 0.0, 3.0
        for _ in range(12):
            mid = (lo + hi) / 2; v = sharp(cv2.GaussianBlur(f, (0, 0), mid)) if mid > 0 else sharp(f)
            lo, hi = (mid, hi) if v > s_to else (lo, mid)
        return ('blur', hi)
    if s_to > s_from * 1.03:
        lo, hi = 0.0, 2.0
        for _ in range(12):
            mid = (lo + hi) / 2; v = sharp(cv2.addWeighted(f, 1 + mid, cv2.GaussianBlur(f, (0, 0), 1.2), -mid, 0))
            lo, hi = (mid, hi) if v < s_to else (lo, mid)
        return ('sharpen', lo)
    return ('none', 0)
def apply_sharp(f, op):
    if op[0] == 'blur' and op[1] > 0.02: return cv2.GaussianBlur(f, (0, 0), op[1])
    if op[0] == 'sharpen' and op[1] > 0.02: return cv2.addWeighted(f, 1 + op[1], cv2.GaussianBlur(f, (0, 0), 1.2), -op[1], 0)
    return f
I = np.float32([[1, 0, 0], [0, 1, 0]]); result = []
for ti, (path, n) in enumerate(specs):
    fs = frames(path, n); s_med = float(np.median([sharp(f) for f in fs[::6]]))
    if target <= 0 and ti == 0: target = s_med  # 0 = match every take to the first (approved) take
    op = set_sharp(fs[len(fs) // 2], s_med, target)
    fs = [apply_sharp(f, op) for f in fs]
    if result:
        prev = result[-1]; C = cv2.invertAffineTransform(affine(prev, fs[0]))
        H, W = prev.shape[:2]; w0 = cv2.warpAffine(fs[0], C, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        off = lab_stats(prev) - lab_stats(w0); m = len(fs)
        for i, f in enumerate(fs):
            k = 1 - i / max(m - 1, 1); k = k * k * (3 - 2 * k)
            g = cv2.warpAffine(f, (I + (C - I) * k).astype(np.float32), (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
            l = cv2.cvtColor(g, cv2.COLOR_BGR2LAB).astype(np.float32) + off * k
            fs[i] = cv2.cvtColor(np.clip(l, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
        print(f'join {ti}: scale {np.hypot(C[0,0],C[1,0]):.4f} shift {C[:,2].round(1)} color {off.round(2)}')
    print(f'take {ti} {path}: {len(fs)} frames, sharp {s_med:.0f} -> op {op[0]} {op[1]:.2f}')
    result += fs
H, W = result[0].shape[:2]
p = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', '25', '-i', '-',
                      '-c:v', 'libx264', '-preset', 'slow', '-crf', '14', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
for f in result: p.stdin.write(f.tobytes())
p.stdin.close(); p.wait(); print(out, len(result), 'frames', len(result) / 25, 's')
