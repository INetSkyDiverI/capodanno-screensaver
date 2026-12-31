"""Contorni delle scritte (da testi/*_m.png) per estruderle in 3D: scritte3d.json."""
import json
from pathlib import Path

import cv2

out = {}
for path in sorted(Path('testi').glob('*_m.png')):
    alpha = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)[..., 3]
    h, w = alpha.shape
    big = cv2.resize(alpha, (w * 3, h * 3), interpolation=cv2.INTER_CUBIC)
    big = cv2.threshold(big, 127, 255, cv2.THRESH_BINARY)[1]
    contours = cv2.findContours(big, cv2.RETR_LIST, cv2.CHAIN_APPROX_TC89_L1)[0]
    polys, small = [], []
    split = (h - 125) if path.stem[0] == 'a' and path.stem[1:3].isdigit() else h   # sotto: nome della lingua
    for c in contours:
        c = cv2.approxPolyDP(c, 1.6, True)
        if len(c) >= 3 and cv2.contourArea(c) > 30:
            (small if c[:, 0, 1].min() / 3 > split else polys).append([[round(float(x) / 3, 2), round(float(y) / 3, 2)] for [[x, y]] in c])
    out[path.stem[:-2]] = {'w': w, 'h': h, 'polys': polys, 'small': small}
Path('scritte3d.json').write_text(json.dumps(out))
print(len(out), 'scritte')
