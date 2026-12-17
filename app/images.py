"""Μικραίνει φωτογραφίες που είναι πολύ μεγάλες για το API."""

import io

from PIL import Image, ImageOps

# Το API δέχεται εικόνες έως 10 MB μετά την κωδικοποίηση base64, που τις μεγαλώνει κατά 1/3.
MAX_IMAGE_BYTES = 10 * 1024 * 1024 * 3 // 4
MAX_SIDE = 3000


def shrink_if_needed(content: bytes) -> bytes:
    """Επιστρέφει την ίδια εικόνα ή, αν είναι πολύ μεγάλη, ένα μικρότερο JPEG."""
    if len(content) <= MAX_IMAGE_BYTES:
        return content
    with Image.open(io.BytesIO(content)) as image:
        # Τα κινητά γράφουν την περιστροφή σε ετικέτα, που χάνεται στην αποθήκευση.
        upright = ImageOps.exif_transpose(image).convert("RGB")
    upright.thumbnail((MAX_SIDE, MAX_SIDE))
    output = io.BytesIO()
    upright.save(output, "JPEG", quality=85)
    return output.getvalue()
