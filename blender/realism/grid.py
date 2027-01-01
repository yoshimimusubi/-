"""python grid.py 出力.mp4 名前一覧(,区切り) コマの親フォルダ : 20 体を 1 画面に並べた一周動画（3 周）"""
import sys, subprocess, cv2, numpy as np
out, names, root = sys.argv[1], sys.argv[2].split(","), sys.argv[3]; C, w, h, n = 4, 640, 360, 30; R = -(-len(names) // C); F = []
for i in range(n):
    I = np.zeros((R * h, C * w, 3), np.uint8)
    for j, a in enumerate(names): m = cv2.imread(f"{root}/{a}/{i:03d}.jpg"); cv2.putText(m, a.split("_")[-1].lstrip("0"), (10, 26), cv2.FONT_HERSHEY_SIMPLEX, .7, (60, 210, 250), 2, cv2.LINE_AA); I[j // C * h:(j // C + 1) * h, j % C * w:(j % C + 1) * w] = m
    F.append(I)
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{C*w}x{R*h}", "-r", "10", "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
for _ in range(3):
    for I in F: p.stdin.write(I.tobytes())
p.stdin.close(); p.wait(); cv2.imwrite(out[:-4] + ".jpg", cv2.resize(np.hstack([F[6], F[20]]), None, fx=.375, fy=.375, interpolation=cv2.INTER_AREA))
