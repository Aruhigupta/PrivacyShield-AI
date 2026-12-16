from io import BytesIO

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfWriter


def printed_document(text, file_format="PDF", *, rotate=False):
    image = Image.new("RGB", (1250, 340), "white")
    draw = ImageDraw.Draw(image)
    draw.text((75, 68), text, font=ImageFont.load_default(size=49), fill="black", spacing=24)
    if rotate:
        image = image.transpose(Image.Transpose.ROTATE_90)
    buffer = BytesIO()
    image.save(buffer, format=file_format)
    return buffer.getvalue()


def combine_pdfs(*pages):
    writer = PdfWriter()
    for page in pages:
        writer.append(BytesIO(page))
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()
