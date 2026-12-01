from PIL import Image
import zxingcpp
from documents.services.document_parser import parse_gs1code
from pdf2image import convert_from_bytes


def extract_barcode(opened_image):
    image = opened_image.convert('L').copy()
    barcodes = zxingcpp.read_barcodes(image, text_mode=zxingcpp.Plain)

    if len(barcodes) == 0:
        return [] 

    decoded_barcodes = []

    width, height = image.size

    for barcode in barcodes:
        pos = barcode.position
        points = [
            {"x": pos.top_left.x, "y": pos.top_left.y},
            {"x": pos.top_right.x, "y": pos.top_right.y},
            {"x": pos.bottom_right.x, "y": pos.bottom_right.y},
            {"x": pos.bottom_left.x, "y": pos.bottom_left.y},
        ]

        xs = [p["x"] for p in points]
        ys = [p["y"] for p in points]

        x = min(xs)
        y = min(ys)
        w = max(xs) - x
        h = max(ys) - y

        result = {
            "text": barcode.text.replace('(', '').replace(')', ''),
            "format": str(barcode.format),
            "parsed": parse_gs1code(scanned_code=barcode.text.replace('(', '').replace(')', '')),
            "x": x,
            "y": y,
            "w": w,
            "h": h,
            "x_pct": round((x / width) * 100, 4),
            "y_pct": round((y / height) * 100, 4),
            "w_pct": round((w / width) * 100, 4),
            "h_pct": round((h / height) * 100, 4),
        }
        decoded_barcodes.append(result)
    return decoded_barcodes

def extract_barcode_from_pdf(file):
    with file.file.open('rb') as f:
        pdf_bytes = f.read()

    # convert pdf to list of PIL images
    pages = convert_from_bytes(pdf_bytes, dpi=300)

    output = []

    for page_num, img in enumerate(pages):
        img = img.convert('L')  # grayscale
        output += extract_barcode(img)

    return output


def extract_barcode_from_image(file):
    with file.file.open('rb') as f:
        image = Image.open(f)
        return extract_barcode(image)


def extract_barcode_from_file(file):
    if file.mime_type == "image/jpeg":
        barcode_data = extract_barcode_from_image(file)
    elif file.mime_type == "application/pdf":
        barcode_data = extract_barcode_from_pdf(file)
    else:
        return

    file.barcode_data = barcode_data
    file.save(update_fields=['barcode_data'])

    return barcode_data


def merge_barcode_parsed(barcodes):
    merged = {}
    conflicts = {}
    gs1_code_found = False

    for code in barcodes:
        parsed = code.get("parsed", {})

        if parsed.get('gs1_code_found'):
            gs1_code_found = True


        for key, value in parsed.items():
            if key not in merged:
                merged[key] = value
            elif merged[key] != value:
                if isinstance(value, list):
                    conflicts.setdefault(key, set()).update([
                        tuple(merged[key]),
                        tuple(value)
                    ])
                else:
                    conflicts.setdefault(key, set()).update([
                        tuple(merged[key]),
                        (value,)
                    ])


    return {
        "gs1_code_found":gs1_code_found,
        "values": merged,
        "conflicts": {k: list(v) for k, v in conflicts.items()},
        "has_conflicts": bool(conflicts),
    }


