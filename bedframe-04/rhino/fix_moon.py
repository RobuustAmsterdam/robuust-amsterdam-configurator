# Moonlight naar Ø14 cm (was Ø16); aan het hoofdbord met de vlakke achterkant tegen de voorzijde van het hoofdbord (zoals Moonlight klein)
import numpy as np
def run(L):
    s = 14.0 / 16.0
    for k in ('moon_hb_pos', 'moon_free_pos', 'moon_free_neg'):
        V, F = L[k]; V = np.asarray(V, float); lo, hi = V.min(0), V.max(0); c = (lo + hi) / 2
        if k == 'moon_hb_pos':
            V = c + (V - c) * s; V[:, 0] += -99.0 - V[:, 0].min()
        else:
            p = c.copy(); p[1] = lo[1] if k.endswith('pos') else hi[1]   # vlakke kant tegen de ligger
            V = p + (V - p) * s
        L[k] = (V, F); print(k, np.round(V.min(0), 2), np.round(V.max(0), 2))
