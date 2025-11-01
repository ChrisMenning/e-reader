#!/usr/bin/env python3
import os
import random
import requests
from io import BytesIO
from PIL import Image
from bs4 import BeautifulSoup
from waveshare_epd import epd7in3f

# --- Configuration ---
PAGE_URL_BASE = "https://obeygiant.com/prints/page/{page}/"
MAX_PAGE      = 22  # approximate number of pages
DOWNLOAD_DIR  = "/home/mcmudgeon/obeygi_images"

# 7-color RGB palette for the display
PALETTE = [
    (255, 255, 255),  # White
    (0, 0, 0),        # Black
    (255, 0, 0),      # Red
    (0, 255, 0),      # Green
    (0, 0, 255),      # Blue
    (255, 255, 0),    # Yellow
    (255, 128, 0)     # Orange
]

# --- Functions ---
def get_random_image_url():
    """Fetch a valid random Obey Giant print URL."""
    for attempt in range(10):
        page = random.randint(1, MAX_PAGE)
        url  = PAGE_URL_BASE.format(page=page)
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        divs = soup.select("div.grid-item.grid-item-print")
        img_urls = []

        for div in divs:
            img_div = div.select_one("div.grid-item-image.lazy")
            if img_div:
                src = img_div.get("data-original") or img_div.get("data-thumbnail")
                if src:
                    # Remove query parameters like ?fit=... or ?resize=...
                    src = src.split("?")[0]
                    # Skip gifs / placeholders
                    if src.lower().endswith((".jpg", ".jpeg", ".png")):
                        if src.startswith("//"):
                            src = "https:" + src
                        elif src.startswith("/"):
                            src = "https://obeygiant.com" + src
                        img_urls.append(src)

        if img_urls:
            return random.choice(img_urls)

    raise RuntimeError("Failed to find a valid image after multiple attempts.")

def download_image(img_url):
    resp = requests.get(img_url, timeout=30)
    resp.raise_for_status()
    return Image.open(BytesIO(resp.content)).convert("RGB")

def scale_to_fit(img, target_w, target_h):
    """Scale image to fit the display while preserving aspect ratio."""
    img_w, img_h = img.size
    ratio = min(target_w / img_w, target_h / img_h)
    new_w = int(img_w * ratio)
    new_h = int(img_h * ratio)
    img_resized = img.resize((new_w, new_h), Image.LANCZOS)

    # Paste onto white background to center
    background = Image.new("RGB", (target_w, target_h), (255, 255, 255))
    offset_x = (target_w - new_w) // 2
    offset_y = (target_h - new_h) // 2
    background.paste(img_resized, (offset_x, offset_y))
    return background

def quantize_to_palette(img, palette):
    """Convert an RGB image to the display’s 7-color palette."""
    # Create a temporary 1x1 palette image
    palette_img = Image.new("P", (1, 1))
    flat = sum(palette, ())
    flat += (0, 0, 0) * (256 - len(palette))  # pad to 256 colors
    palette_img.putpalette(flat)
    return img.quantize(palette=palette_img)

# --- Main ---
def main():
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    # Initialize display
    epd = epd7in3f.EPD()
    epd.init()
    epd.Clear()
    WIDTH, HEIGHT = epd.height, epd.width  # default orientation

    # Fetch a random image
    print("Fetching random image URL …")
    img_url = get_random_image_url()
    print("Selected image:", img_url)
    img = download_image(img_url)

    # Scale and quantize
    print("Scaling to fit …")
    img_fit = scale_to_fit(img, WIDTH, HEIGHT)
    print("Quantizing to 7-color palette …")
    img_pal = quantize_to_palette(img_fit, PALETTE)

    # Display
    print("Displaying on e-paper …")
    epd.display(epd.getbuffer(img_pal.convert("RGB")))
    epd.sleep()
    print("Done.")

if __name__ == "__main__":
    main()
