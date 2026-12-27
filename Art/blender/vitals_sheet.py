"""One sheet out of the pictures of vitals.py: python vitals_sheet.py <their folder> <Vitals.png>"""
import sys, cv2, numpy as np
R, OUT = sys.argv[1:3]
P = {n: cv2.imread(f'{R}/{n}.png', cv2.IMREAD_UNCHANGED) for n in ('plate', 'fill', 'wolf', 'food', 'heat')}
def end(half):  # the bright edge where the light stops, smooth on all sides; it lies on the cut of the light and hides it
    n = 8; m = np.zeros((32 * n, 32 * n), np.uint8); cv2.rectangle(m, (int(13.8 * n), int((16 - 2 * half) * n)), (int(18.2 * n) - 1, int((16 + 2 * half) * n) - 1), 255, -1)
    return np.dstack([np.full((32, 32, 3), 255, np.uint8), cv2.resize(m, (32, 32), interpolation=cv2.INTER_AREA)])
P['end5'], P['end4'] = end(4.1), end(3.1)
sheet = np.zeros((544, 1024, 4), np.uint8)
for name, x, y in (('plate', 0, 0), ('fill', 0, 272), ('wolf', 704, 0), ('food', 704, 144), ('heat', 800, 144), ('end5', 704, 240), ('end4', 752, 240)):
    p = P[name]
    # clear pixels take the colour of the nearest one that is drawn, or the edges would get a dark seam where the engine makes it smaller
    clear = (p[:, :, 3] < 8).astype(np.uint8)
    _, near = cv2.distanceTransformWithLabels(clear, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    of = np.zeros((near.max() + 1, 3), np.uint8); of[near[clear == 0]] = p[clear == 0][:, :3]
    p[:, :, :3][clear == 1] = of[near[clear == 1]]
    sheet[y:y + p.shape[0], x:x + p.shape[1]] = p
cv2.imwrite(OUT, sheet)
