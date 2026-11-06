"""Why satellites detect fire with mid-infrared (~4 um) light: a Planck's-law toy calculation.
A pixel is part fire (1000 K) and part ground (300 K). We compute the pixel's apparent
(brightness) temperature at 3.9 um (mid-IR) and 11 um (thermal IR)."""
import numpy as np
C1, C2 = 1.191042e8, 1.4387752e4          # W um^4 m^-2 sr^-1, um K
B = lambda lam, T: C1 / (lam**5 * (np.exp(C2 / (lam * T)) - 1))
Tb = lambda lam, L: C2 / (lam * np.log(1 + C1 / (lam**5 * L)))
print("Wien peak wavelength: ground 300 K = %.1f um, flames 1000 K = %.1f um" % (2898 / 300, 2898 / 1000))
for lam in [3.9, 11.0]:
    print(f"At {lam} um, a 1000 K surface is {B(lam,1000)/B(lam,300):,.0f}x brighter than 300 K ground")
pix = 375 * 375
print("\nVIIRS 375 m pixel (140,625 m^2) with a small 1000 K fire inside; ground 300 K")
print(f"{'fire area m^2':>14} {'fraction':>10} {'Tb 3.9um (K)':>13} {'Tb 11um (K)':>12} {'difference':>10}")
for area in [0, 10, 50, 100, 500, 1000, 5000]:
    p = area / pix
    t4 = Tb(3.9, p * B(3.9, 1000) + (1 - p) * B(3.9, 300)); t11 = Tb(11, p * B(11, 1000) + (1 - p) * B(11, 300))
    print(f"{area:>14} {p:>10.5f} {t4:>13.1f} {t11:>12.1f} {t4 - t11:>10.1f}")
