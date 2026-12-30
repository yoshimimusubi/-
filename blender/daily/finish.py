"""python finish.py 作業フォルダ 2026-12-26 ：final/ のコマを名前つきの動画につなぎ、一覧画像と .blend の zip も作る"""
import sys, os, re, glob, subprocess, zipfile
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont
S, day = sys.argv[1:3]; here = os.path.dirname(os.path.abspath(__file__)); out = S + "/deliver"; os.makedirs(out + "/clips", exist_ok=True)
num = lambda n: n.split("_")[0][1:]  # m07_tapir → 07、m100_moth → 100
F = lambda n: ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc", n)
M = [(os.path.basename(f)[:-3], re.search(r'shoot\(sys\.argv\[1\], "\w+", "([^"]+)"', open(f).read()).group(1)) for f in sorted(glob.glob(f"{here}/{day}/m*.py"), key=lambda f: int(num(os.path.basename(f))))]


def ref(n): return Image.open(f"{S}/ref/{num(n)}.jpg").convert("RGB")


def clip(m):
    n, t = m; fr = sorted(glob.glob(f"{S}/final/{n}/[0-9][0-9][0-9][0-9].png")); W, H = Image.open(fr[0]).size; im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im)
    r = ref(n); r = r.resize((256, 256 * r.height // r.width)); x, y = W - 256 - 22, 22; d.rectangle((x - 3, y - 3, x + 258, y + r.height + 2), fill=(225, 225, 220, 255)); im.paste(r, (x, y)); d.rectangle((x, y + r.height - 24, x + 82, y + r.height), fill=(20, 20, 20, 210)); d.text((x + 8, y + r.height - 21), "元の画像", font=F(17), fill="white")
    d.rectangle((0, H - 78, 30 + max(d.textlength(t, font=F(34)) + 80 + 28 * (len(num(n)) - 2), 300), H - 24), fill=(15, 17, 19, 175)); d.rectangle((0, H - 78, 8, H - 24), fill=(214, 160, 30, 255)); d.text((26, H - 69), num(n), font=F(34), fill=(230, 175, 45)); d.text((26 + 28 * len(num(n)), H - 69), t, font=F(34), fill="white")
    im.save(f"{out}/{n}.png"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", f"{S}/final/{n}/%04d.png", "-i", f"{out}/{n}.png", "-filter_complex", "overlay=format=auto,format=yuv420p", "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-threads", "2", f"{out}/clips/{n}.mp4"], check=True); os.remove(f"{out}/{n}.png"); return n, len(fr)


with ThreadPoolExecutor(2) as ex: R = list(ex.map(clip, M))
print(R); open(out + "/l.txt", "w").write("".join(f"file 'clips/{n}.mp4'\n" for n, _ in M)); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", out + "/l.txt", "-c", "copy", "-movflags", "+faststart", f"{out}/zoid_{day}.mp4"], check=True)
cw, ch, c = 480, 270, 4; rows = -(-len(M) // c); sh = Image.new("RGB", (cw * c, (ch + 34) * rows), (18, 20, 22)); d = ImageDraw.Draw(sh)
for i, (n, t) in enumerate(M): x, y = i % c * cw, i // c * (ch + 34); sh.paste(Image.open(f"{S}/final/{n}/0001.png").convert("RGB").resize((cw, ch)), (x, y)); r = ref(n).resize((128, 96)); sh.paste(r, (x + cw - 130, y + 2)); d.text((x + 10, y + ch + 5), f"{num(n)}  {t}", font=F(20), fill="white")
sh.save(f"{out}/zoid_{day}_ichiran.jpg", quality=90)
with zipfile.ZipFile(f"{out}/zoid_{day}_blend.zip", "w", zipfile.ZIP_DEFLATED) as z: [z.write(f"{S}/fb/{n}.blend", f"{num(n)}_{t}.blend") for n, t in M]
print({os.path.basename(f): round(os.path.getsize(f) / 1e6, 1) for f in glob.glob(out + "/zoid*")})
