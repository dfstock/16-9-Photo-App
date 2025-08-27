# save as batch_16x9_windnd.py
import os, shutil, re
from math import isclose
from datetime import datetime
from tkinter import Button, Label, filedialog, StringVar, BooleanVar, END, HORIZONTAL
from tkinter import ttk, Entry, Listbox, SINGLE, Scale, Tk
from PIL import Image, ImageOps
import windnd  # pip install windnd
from ttkthemes import ThemedTk

# Optional HEIC support
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except Exception:
    pass

RATIO_TOL = 0.01
VALID_EXT = {".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff",
             ".JPG", ".JPEG", ".PNG", ".WEBP", ".HEIC", ".TIF", ".TIFF"}

# Aspect ratio options
RATIO_CHOICES = ["16:9", "4:3", "3:2", "1:1", "5:4", "21:9"]
def ratio_str_to_float(s: str) -> float:
    a, b = s.split(":")
    return float(a) / float(b)

def is_image(path: str) -> bool:
    return os.path.splitext(path)[1] in VALID_EXT

# natural sort by filename
_num = re.compile(r'(\d+)')
def natural_key(path: str):
    name = os.path.basename(path).lower()
    return [int(t) if t.isdigit() else t for t in _num.split(name)]

def sort_listbox(lb: Listbox):
    items = list(lb.get(0, END))
    items.sort(key=natural_key)
    lb.delete(0, END)
    for p in items:
        lb.insert(END, p)

def crop_to_ratio(img: Image.Image, target_ratio: float) -> Image.Image:
    w, h = img.size
    cur_ratio = w / h
    if isclose(cur_ratio, target_ratio, rel_tol=RATIO_TOL, abs_tol=RATIO_TOL):
        return img
    if cur_ratio > target_ratio:
        new_w = int(h * target_ratio)
        left = (w - new_w) // 2
        box = (left, 0, left + new_w, h)
    else:
        new_h = int(w / target_ratio)
        top = (h - new_h) // 2
        box = (0, top, w, top + new_h)
    return img.crop(box)

def save_jpeg_under_size(im: Image.Image, out_path: str, target_bytes: int, exif=None, icc_profile=None, progressive=False):
    low, high = 30, 100
    best_q = None
    while low <= high:
        q = (low + high) // 2
        im.save(out_path, "JPEG", quality=q, subsampling=0, optimize=False,
                exif=exif, icc_profile=icc_profile, progressive=progressive)
        if os.path.getsize(out_path) <= target_bytes:
            best_q = q
            low = q + 1
        else:
            high = q - 1
    if best_q is None:
        im.save(out_path, "JPEG", quality=30, subsampling=0, optimize=False,
                exif=exif, icc_profile=icc_profile, progressive=progressive)
    else:
        im.save(out_path, "JPEG", quality=best_q, subsampling=0, optimize=False,
                exif=exif, icc_profile=icc_profile, progressive=progressive)

def save_jpeg_best(im: Image.Image, out_path: str, exif=None, icc_profile=None, jpeg_quality=None):
    im2 = im if im.mode in ("RGB", "L") else im.convert("RGB")
    try:
        if jpeg_quality is None:
            im2.save(out_path, "JPEG",
                     quality="keep", subsampling="keep",
                     progressive=False, optimize=False,
                     exif=exif, icc_profile=icc_profile)
        else:
            im2.save(out_path, "JPEG",
                     quality=int(jpeg_quality), subsampling=0,
                     progressive=False, optimize=False,
                     exif=exif, icc_profile=icc_profile)
    except Exception:
        q = 100 if jpeg_quality is None else int(jpeg_quality)
        im2.save(out_path, "JPEG",
                 quality=q, subsampling=0,
                 progressive=False, optimize=False,
                 exif=exif, icc_profile=icc_profile)

# ---------- UI ----------
root = ThemedTk(theme="equilux")  # Try "equilux", "scidgrey", "scidblue", etc. for better dark mode
root.title("Batch Aspect Ratio Converter, Drag and Drop (Windows)")
root.configure(bg="#23272e")  # Match dark theme background

def set_dark(widget):
    try:
        widget.configure(bg="#23272e", fg="#e0e0e0", highlightbackground="#2c313c", insertbackground="#e0e0e0")
    except Exception:
        pass

job_var = StringVar()
date_var = StringVar()
ratio_var = StringVar(value=RATIO_CHOICES[0])

def add_files_dialog():
    files = filedialog.askopenfilenames(
        title="Select images",
        filetypes=[("Images", "*.jpg *.jpeg *.png *.webp *.heic *.tif *.tiff"), ("All files", "*.*")]
    )
    existing = set(files_list.get(0, END))
    added = False
    for f in files:
        if is_image(f) and f not in existing:
            files_list.insert(END, f)
            added = True
    if added:
        sort_listbox(files_list)
    status.set(f"{files_list.size()} file(s) ready")

def clear_list():
    files_list.delete(0, END)
    status.set("Ready")

ttk.Label(root, text="Job #").grid(row=0, column=0, sticky="w", padx=6, pady=(8,2))
ttk.Entry(root, textvariable=job_var, width=18).grid(row=0, column=1, sticky="w", padx=6, pady=(8,2))
ttk.Label(root, text="Date (MM/DD/YYYY or YYYY-MM-DD)").grid(row=0, column=2, sticky="w", padx=6, pady=(8,2))
ttk.Entry(root, textvariable=date_var, width=20).grid(row=0, column=3, sticky="w", padx=6, pady=(8,2))
ttk.Label(root, text="Target aspect ratio").grid(row=1, column=0, sticky="w", padx=6)
ttk.Combobox(root, textvariable=ratio_var, values=RATIO_CHOICES, state="readonly", width=10).grid(row=1, column=1, sticky="w", padx=6)
ttk.Label(root, text="Drop images here, or click Add Files").grid(row=2, column=0, columnspan=4, sticky="w", padx=6, pady=(8,2))

files_list = Listbox(root, width=78, height=10, selectmode=SINGLE)
set_dark(files_list)
files_list.grid(row=3, column=0, columnspan=4, padx=6, sticky="nsew")

ttk.Button(root, text="Add Files", command=add_files_dialog, width=12).grid(row=4, column=0, padx=6, pady=6, sticky="w")
ttk.Button(root, text="Clear", command=clear_list, width=10).grid(row=4, column=1, padx=6, pady=6, sticky="w")

out_var = StringVar()
ttk.Label(root, text="Output folder").grid(row=5, column=0, sticky="w", padx=6)
ttk.Entry(root, textvariable=out_var, width=54).grid(row=5, column=1, columnspan=2, padx=6, sticky="we")
ttk.Button(root, text="Browse", command=lambda: out_var.set(filedialog.askdirectory(title="Select output folder") or out_var.get()), width=10).grid(row=5, column=3, padx=6)

size_chk = BooleanVar(value=True)
ttk.Checkbutton(root, text="Limit output size", variable=size_chk).grid(row=6, column=0, sticky="w", padx=6)
ttk.Label(root, text="MB").grid(row=6, column=1, sticky="w", padx=(120,0))

size_mb = ttk.Entry(root, width=6)
size_mb.insert(0, "3")
size_mb.grid(row=6, column=1, sticky="w", padx=(80,0))

quality_chk = BooleanVar(value=False)
ttk.Checkbutton(root, text="Set JPEG quality", variable=quality_chk).grid(row=7, column=0, sticky="w", padx=6)

quality_slider = ttk.Scale(root, from_=60, to=100, orient=HORIZONTAL, length=180)
quality_slider.set(100)
quality_slider.grid(row=7, column=1, sticky="w", padx=(6,0))

ttk.Button(root, text="Process", command=lambda: process(), width=14).grid(row=8, column=0, padx=6, pady=10)
pb = ttk.Progressbar(root, length=460)
pb.grid(row=8, column=1, columnspan=3, padx=6, sticky="we")

status = StringVar(value="Ready")
ttk.Label(root, textvariable=status).grid(row=9, column=0, columnspan=4, padx=6, pady=(0,8), sticky="w")

root.columnconfigure(1, weight=1)
root.rowconfigure(3, weight=1)

# ---------- core processing ----------
def parse_date_yyyymmdd(s: str) -> str:
    s = s.strip()
    fmts = ["%m/%d/%Y", "%Y-%m-%d", "%Y/%m/%d", "%m-%d-%Y"]
    for f in fmts:
        try:
            dt = datetime.strptime(s, f)
            return dt.strftime("%Y%m%d")
        except ValueError:
            continue
    raise ValueError("Invalid date. Use MM/DD/YYYY or YYYY-MM-DD.")     

# Example: set desired output resolution for 16:9
TARGET_RESOLUTIONS = {
    "16:9": (1920, 1080),
    "4:3": (1600, 1200),
    "3:2": (1800, 1200),
    "1:1": (1200, 1200),
    "5:4": (1250, 1000),
    "21:9": (2100, 900)
}

def process():
    # enforce sorted order
    sort_listbox(files_list)

    out_dir = out_var.get().strip()
    if not out_dir:
        status.set("Pick an output folder"); return
    if not os.path.isdir(out_dir):
        status.set("Output folder does not exist"); return

    job = job_var.get().strip()
    date_str = date_var.get().strip()
    if not job:
        status.set("Enter Job #"); return
    if not date_str:
        status.set("Enter Date"); return
    try:
        ymd = parse_date_yyyymmdd(date_str)
    except ValueError as e:
        status.set(str(e)); return

    target_ratio = ratio_str_to_float(ratio_var.get())

    items = list(files_list.get(0, END))
    if not items:
        status.set("Add or drop image files"); return

    # size cap
    size_cap_bytes = None
    if size_chk.get():
        try:
            mb = float(size_mb.get())
            size_cap_bytes = int(mb * 1024 * 1024)
        except ValueError:
            size_cap_bytes = None

    # manual JPEG quality when not using size cap
    manual_jpeg_quality = None
    if quality_chk.get() and not size_cap_bytes:
        manual_jpeg_quality = int(quality_slider.get())

    pb["value"] = 0
    pb["maximum"] = len(items)
    count = 0

    for i, src in enumerate(items, 1):
        try:
            ext = os.path.splitext(src)[1].lower()
            is_src_jpeg = ext in (".jpg", ".jpeg")

            with Image.open(src) as im:
                im = ImageOps.exif_transpose(im)
                exif = im.info.get("exif")
                icc_profile = im.info.get("icc_profile")

                w, h = im.size
                cur_ratio = w / h
                needs_crop_flag = needs_crop(cur_ratio, target_ratio)
                needs_cap_flag = needs_size_cap(size_cap_bytes)

                count += 1
                base_name = f"{job}_{ymd}_{count}"
                out_path = os.path.join(out_dir, f"{base_name}.jpg")  # always .jpg output

                # If source is JPEG, ratio already matches, no size cap, just copy bytes, rename to .jpg
                if is_src_jpeg and not needs_crop_flag and not needs_cap_flag:
                    shutil.copyfile(src, out_path)
                else:
                    out_img = crop_to_ratio(im, target_ratio) if needs_crop_flag else im

                    # Resize to target resolution if desired
                    target_res = TARGET_RESOLUTIONS.get(ratio_var.get())
                    if target_res:
                        out_img = out_img.resize(target_res, Image.LANCZOS)

                    if needs_cap_flag:
                        out_rgb = out_img.convert("RGB")
                        save_jpeg_under_size(out_rgb, out_path, size_cap_bytes, exif=exif, icc_profile=icc_profile)
                    else:
                        save_jpeg_best(out_img, out_path, exif=exif, icc_profile=icc_profile,
                                       jpeg_quality=manual_jpeg_quality)

        except Exception as e:
            print("Skip:", src, e)

        pb["value"] = i
        root.update_idletasks()

    status.set(f"Done, saved {count} file(s)")

if __name__ == "__main__":
    root.mainloop()


    # To build EXE: pyinstaller --onefile --windowed batch_16x9_windnd.py    # To build EXE: pyinstaller --onefile --windowed batch_16x9_windnd.py