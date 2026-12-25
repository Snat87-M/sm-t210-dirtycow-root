from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 640
BG, FG, MUT, GRN, AMB, DIM = "#0d1117", "#e6edf3", "#8b949e", "#3fb950", "#d29922", "#161b22"

img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

F = "/usr/share/fonts/truetype/dejavu/"
mono_s  = ImageFont.truetype(F + "DejaVuSansMono.ttf", 22)
mono_m  = ImageFont.truetype(F + "DejaVuSansMono.ttf", 27)
mono_b  = ImageFont.truetype(F + "DejaVuSansMono-Bold.ttf", 132)
sans_b  = ImageFont.truetype(F + "DejaVuSans-Bold.ttf", 44)
sans_m  = ImageFont.truetype(F + "DejaVuSans.ttf", 25)

# barra de acento
d.rectangle([0, 0, 8, H], fill=GRN)
# rejilla tenue
for x in range(0, W, 40):
    d.line([(x, 0), (x, H)], fill="#11161d")
for y in range(0, H, 40):
    d.line([(0, y), (W, y)], fill="#11161d")

x = 64
d.text((x, 58),  "SAMSUNG GALAXY TAB 3 7.0  ·  SM-T210  ·  lt02wifi", font=mono_s, fill=MUT)
d.text((x, 104), "uid=0", font=mono_b, fill=GRN)
d.text((x, 254), "real root on Android 4.4.2", font=sans_b, fill=FG)

# caja tipo terminal
box = [x, 340, W - 64, 470]
d.rounded_rectangle(box, 12, fill=DIM, outline="#30363d")
lines = [
    ("ctx=", "u:r:init:s0"),
    ("euid=", "0"),
    ("escritos=", "7294976"),
]
ty = 358
for k, v in lines:
    d.text((x + 24, ty), k, font=mono_m, fill=MUT)
    kw = d.textlength(k, font=mono_m)
    d.text((x + 24 + kw, ty), v, font=mono_m, fill=GRN)
    ty += 34

d.text((x, 500), "Dirty COW (CVE-2016-5195)  →  ctl.start dumpstate  →  u:r:init:s0",
       font=mono_s, fill=FG)
d.text((x, 536), "no Odin  ·  no custom recovery  ·  no unlocked bootloader",
       font=mono_s, fill=AMB)
d.text((x, 578), "github.com/Snat87-M/sm-t210-dirtycow-root", font=mono_s, fill=MUT)

# sello TWRP
tw = d.textlength("TWRP 2.8.1.0 r5", font=mono_s)
d.rounded_rectangle([W - 64 - tw - 28, 574, W - 64, 610], 8, outline=GRN)
d.text((W - 64 - tw - 14, 581), "TWRP 2.8.1.0 r5", font=mono_s, fill=GRN)

img.save("docs/social-preview.png", optimize=True)
print("docs/social-preview.png", img.size)
