"""Prepara i fondali dai due formati a partire da terracina.png (alfa = terra, davanti ai fuochi)."""
import cv2
import numpy as np

src = cv2.imread('terracina.png')
S = 3840 / src.shape[1]
big = cv2.resize(src, (3840, round(src.shape[0] * S)), interpolation=cv2.INTER_LANCZOS4)
big = np.clip(cv2.addWeighted(big, 1.25, cv2.GaussianBlur(big, (0, 0), 1.6), -.25, 0), 0, 255)
water = round(483 * S)                     # riga della spiaggia


def land_mask(img, quay):
    """Cielo = azzurro; da ogni colonna, tutto ciò che sta sotto il primo punto diverso è terra."""
    b, g, r = (cv2.GaussianBlur(img, (0, 0), 1.0)[..., c].astype(np.float32) for c in range(3))
    other = ~((b > 45) & (b > r * 1.7) & (b > g * 1.25))
    other = cv2.morphologyEx(other.astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    other[:int(quay * .35)] = 0
    other[quay - 6:] = 1
    first = other.argmax(axis=0)
    # via le punte sottili prese dalle nuvole: apertura del profilo (in altezza)
    height = (img.shape[0] - first).astype(np.float32)[None, :]
    first = img.shape[0] - cv2.morphologyEx(height, cv2.MORPH_OPEN, np.ones((1, 23), np.uint8))[0].astype(int)
    mask = (np.arange(img.shape[0])[:, None] >= first[None, :]).astype(np.uint8) * 255
    return cv2.GaussianBlur(mask, (0, 0), .8)


def save(path, img, quay):
    cv2.imwrite(path, np.dstack([img, land_mask(img, quay)]))


# panorama: la spiaggia alla riga 849
top = water - 849
save('citta.png', big[top:top + 1080], 849)

# verticale: monte e tempio, spiaggia alla riga 1600, cielo prolungato in alto
crop = big[:, 2500:3580]
offset = 1600 - water
sky = cv2.blur(cv2.resize(crop[:6], (1080, 1), interpolation=cv2.INTER_AREA), (301, 1))
canvas = np.repeat(sky, 1920, axis=0)
part = crop[:1920 - offset]
canvas[offset:offset + len(part)] = part
seam = 120                                # sfumatura tra cielo prolungato e foto
ramp = np.linspace(0, 1, seam)[:, None, None]
canvas[offset:offset + seam] = canvas[offset - 1:offset] * (1 - ramp) + canvas[offset:offset + seam] * ramp
save('vert/citta.png', canvas, 1600)
