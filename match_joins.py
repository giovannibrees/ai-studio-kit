"""Match chained takes at the join: measure the affine step between the outgoing last frame and the incoming first frame
(background features, LK flow, RANSAC), then warp the incoming take by its inverse so the join has no hop.
ease=1 lets the correction fade to identity over the take, which reads as the camera continuing its slow pull-back.
Usage: match_joins.py out_last_frame.png in.mp4 out.mp4 [ease] [prior_matrix.npy]   (writes out.mp4.npy = applied start matrix)"""
import sys, subprocess, cv2, numpy as np
ref, src, dst = sys.argv[1], sys.argv[2], sys.argv[3]
ease = len(sys.argv) > 4 and sys.argv[4] == '1'
a = cv2.imread(ref); cap = cv2.VideoCapture(src); fps = cap.get(5); W, H = int(cap.get(3)), int(cap.get(4))
frames = []
while True:
    ok, f = cap.read()
    if not ok: break
    frames.append(f)
ga, gb = cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
mask = np.full(ga.shape, 255, np.uint8); mask[int(H*0.2):, int(W*0.13):int(W*0.83)] = 0  # background only: the walking leads fill the lower middle
p = cv2.goodFeaturesToTrack(ga, 800, 0.01, 8, mask=mask); q, st, _ = cv2.calcOpticalFlowPyrLK(ga, gb, p, None)
M, _ = cv2.estimateAffinePartial2D(p[st == 1], q[st == 1], method=cv2.RANSAC)
C = cv2.invertAffineTransform(M)
s = np.hypot(C[0, 0], C[1, 0]); print('correction scale', round(s, 4), 'shift', C[:, 2].round(1))
I = np.float32([[1, 0, 0], [0, 1, 0]]); n = len(frames)
# color match: per-channel mean and spread of the incoming first frame matched to the outgoing frame (Lab), eased out with the warp
wf0 = cv2.warpAffine(frames[0], C, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
la, lb = [cv2.cvtColor(x, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32) for x in (a, wf0)]
mu_a, sd_a, mu_b, sd_b = la.mean(0), la.std(0) + 1e-3, lb.mean(0), lb.std(0) + 1e-3
print('color step Lab mean', (mu_a - mu_b).round(2), 'spread ratio', (sd_a / sd_b).round(3))
def colormatch(f, k):
    l = cv2.cvtColor(f, cv2.COLOR_BGR2LAB).astype(np.float32)
    g = 1 + (sd_a / sd_b - 1) * k; o = (mu_a - mu_b) * k
    l = (l - mu_b) * g + mu_b + o
    return cv2.cvtColor(np.clip(l, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)
p2 = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(fps), '-i', '-',
                       '-i', src, '-map', '0:v', '-map', '1:a?', '-c:a', 'copy', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', dst], stdin=subprocess.PIPE)
for i, f in enumerate(frames):
    k = (1 - i / (n - 1)) if ease else 1.0
    k = k * k * (3 - 2 * k) if ease else k
    T = (I + (C - I) * k).astype(np.float32)
    kc = 1 - i / (n - 1); kc = kc * kc * (3 - 2 * kc)
    p2.stdin.write(colormatch(cv2.warpAffine(f, T, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT), kc).tobytes())
p2.stdin.close(); p2.wait(); print(dst)
