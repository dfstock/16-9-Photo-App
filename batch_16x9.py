# save as batch_16x9.py
import os
from tkinter import Tk, Button, Label, filedialog, StringVar, Checkbutton, BooleanVar
from tkinter import ttk, Entry
from PIL import Image

TARGET_RATIO = 16 / 9
VALID_EXT = {".jpg", ".jpeg", ".png", ".JPG", ".JPEG", ".PNG"}

def pick_input():
    p = filedialog.askdirectory(title="Select input folder")
    if p:
        in_var.set(p)

def pick_output():
    p = filedialog.askdirectory(title="Select output folder")
    if p:
        out_var.set(p)

def to_16x9(img: Image.Image) -> Image.Image:
    w, h = img.size
    cur_ratio = w / h
    if cur_ratio > TARGET_RATIO:
        # too wide, crop width
        new_w = int(h * TARGET_RATIO)
        left = (w - new_w) // 2
        box = (left, 0, left + new_w, h)
    else:
        # too tall, crop height
        new_h = int(w / TARGET_RATIO)
        top = (h - new_h) // 2
        box = (0, top, w, top + new_h)
    return img.crop(box)

def save_jpeg_under_size(im: Image.Image, out_path: str, target_bytes: int) -> None:
    """
    Save JPEG, using binary search on quality to go under target_bytes.
    Bounds 30..95 to keep quality reasonable.
    """
    low, high = 30, 95
    best = None
    while low <= high:
        q = (low + high) // 2
        im.save(out_path, "JPEG", quality=q, optimize=True)
        size = os.path.getsize(out_path)
        if size <= target_bytes:
            best = q
            low = q + 1  # try higher quality while staying under limit
        else:
            high = q - 1
    if best is None:
        # could not reach target within bounds, fall back to low quality
        im.save(out_path, "JPEG", quality=30, optimize=True)
    else:
        im.save(out_path, "JPEG", quality=best, optimize=True)

def process():
    inf, outf = in_var.get(), out_var.get()
    if not inf or not outf:
        status.set("Pick input and output folders")
        return

    files = [f for f in os.listdir(inf) if os.path.splitext(f)[1] in VALID_EXT]
    if not files:
        status.set("No images found")
        return

    try:
        tgt_w = int(resize_w.get())
        tgt_h = int(resize_h.get())
    except ValueError:
        tgt_w = tgt_h = None

    pb["value"] = 0
    pb["maximum"] = len(files)

    count = 0
    for i, fname in enumerate(files, 1):
        in_path = os.path.join(inf, fname)
        try:
            with Image.open(in_path) as im:
                im = im.convert("RGB")
                im2 = to_16x9(im)

                if resize_chk.get() and tgt_w and tgt_h:
                    im2 = im2.resize((tgt_w, tgt_h), Image.LANCZOS)

                base, _ = os.path.splitext(fname)
                out_name = f"{base}_16x9.jpg"
                out_path = os.path.join(outf, out_name)

                if size_chk.get():
                    # target size in MB
                    target_mb = float(size_mb.get())
                    target_bytes = int(target_mb * 1024 * 1024)
                    save_jpeg_under_size(im2, out_path, target_bytes)
                else:
                    im2.save(out_path, "JPEG", quality=92, optimize=True)

                count += 1
        except Exception as e:
            print("Skip:", fname, e)

        pb["value"] = i
        root.update_idletasks()

    status.set(f"Done, saved {count} file(s)")

# UI
root = Tk()
root.title("Batch 16:9 Converter")

in_var = StringVar()
out_var = StringVar()
status = StringVar(value="Ready")

Label(root, text="Input folder").grid(row=0, column=0, sticky="w", padx=6, pady=6)
ttk.Entry(root, textvariable=in_var, width=54).grid(row=0, column=1, padx=6)
Button(root, text="Browse", command=pick_input, width=10).grid(row=0, column=2, padx=6)

Label(root, text="Output folder").grid(row=1, column=0, sticky="w", padx=6, pady=6)
ttk.Entry(root, textvariable=out_var, width=54).grid(row=1, column=1, padx=6)
Button(root, text="Browse", command=pick_output, width=10).grid(row=1, column=2, padx=6)

# Resize option
resize_chk = BooleanVar(value=False)
Checkbutton(root, text="Also resize to", variable=resize_chk).grid(row=2, column=0, sticky="w", padx=6)
resize_w = Entry(root, width=7)
resize_h = Entry(root, width=7)
resize_w.insert(0, "1920")
resize_h.insert(0, "1080")
resize_w.grid(row=2, column=1, sticky="w", padx=(6, 0))
Label(root, text="x").grid(row=2, column=1, sticky="w", padx=(68, 0))
resize_h.grid(row=2, column=1, sticky="w", padx=(80, 0))

# Size limit option
size_chk = BooleanVar(value=True)
Checkbutton(root, text="Limit output size", variable=size_chk).grid(row=3, column=0, sticky="w", padx=6)
Label(root, text="MB").grid(row=3, column=1, sticky="w", padx=(120, 0))
size_mb = Entry(root, width=6)
size_mb.insert(0, "3")
size_mb.grid(row=3, column=1, sticky="w", padx=(80, 0))

Button(root, text="Convert to 16:9", command=process, width=20).grid(row=4, column=0, padx=6, pady=10)
pb = ttk.Progressbar(root, length=380)
pb.grid(row=4, column=1, padx=6, sticky="we")
Label(root, textvariable=status).grid(row=5, column=0, columnspan=3, padx=6, pady=6, sticky="w")

root.columnconfigure(1, weight=1)
root.mainloop()
