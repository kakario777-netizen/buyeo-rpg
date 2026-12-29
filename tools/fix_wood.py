"""남주인공 목검 옆걸음 8번째 칸: 회색으로 나온 칼날을 나무색으로"""
import numpy as np
from PIL import Image
for c in range(4):
    f = f'godot/img/chr/player_m_{c}_wood_walk.png'; A = np.array(Image.open(f).convert('RGBA'))
    ref = A[144:288, 3*160:4*160]; r = ref[86:130, 15:52].reshape(-1, 4).astype(int); r = r[r[:, 3] > 128][:, :3]
    r = r[(r[:, 0] - r[:, 2] > 25) & (r.sum(1) > 150)]; r = r[np.argsort(r.sum(1))]
    C = A[144:288, 7*160:8*160].astype(int); p = C[..., :3]; m = (C[..., 3] > 128) & (np.ptp(p, axis=2) < 40) & (p.sum(2) > 150)
    box = np.zeros_like(m); box[88:128, 38:66] = 1; m &= box.astype(bool); v = p[m].sum(1); print(f, m.sum())
    if not m.any(): continue
    q = np.argsort(np.argsort(v)) / max(1, len(v) - 1); new = r[(q * (len(r) - 1)).astype(int)]
    A[144:288, 7*160:8*160][m, :3] = new
    A[288:432, 7*160:8*160] = A[144:288, 7*160:8*160][:, ::-1]
    Image.fromarray(A).save(f)
