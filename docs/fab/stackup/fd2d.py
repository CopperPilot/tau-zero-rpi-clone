"""2D finite-volume electrostatic solver for PCB transmission-line impedance (quasi-TEM).
Graded tensor mesh, trapezoidal copper (top = base - 0.7 mil as in JLC's calculator notes),
solder mask (Er 3.8; 1.2 mil on laminate, 0.6 mil on copper, conformal on side walls),
air above. Z = 376.73/sqrt(E*E0) form (see zline). Units: mm."""
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
ETA0 = 376.730313
MIL = 0.0254
TRAP = 0.7*MIL           # top width = base - 0.7 mil
MASK_FLAT = 1.2*MIL      # on laminate
MASK_CU = 0.6*MIL        # above copper
ER_MASK = 3.8

def grid1d(keys, hmin, grow, hmax, near):
    """keys sorted coords; near(y)->distance to feature (for grading)."""
    pts = [keys[0]]
    for a, b in zip(keys[:-1], keys[1:]):
        L = b - a
        if L < 1e-9: continue
        d = min(near(a), near(b), near(0.5*(a+b)))
        h = min(hmax, hmin + grow*d)
        n = max(1, int(np.ceil(L/h - 1e-9)))
        pts.extend(a + L*np.arange(1, n+1)/n)
    return np.array(pts)

def solve(layers_er, polys, volts, mask_on, hmin=0.004, grow=0.12, hmax=0.15, side=1.2,
          y_open_top=None, fixed_planes=(), eps_override=None):
    """layers_er: list of (y0,y1,er) dielectric slabs (bottom to top) covering plane-to-plane or plane to air.
    polys: list of polygons [(x,y)...] copper conductors (signal). volts: potential for each.
    fixed_planes: list of y positions of grounded planes (bottom/top boundaries are Dirichlet at 0 V).
    mask_on: (y_surface, [slab: laminate surface y]) or None. Returns energy E (normalised, eps0 factored)."""
    ylo = layers_er[0][0]; yhi = layers_er[-1][1]
    xs_all = [p[0] for poly in polys for p in poly]
    xlo, xhi = min(xs_all) - side, max(xs_all) + side
    ykeys = {ylo, yhi}
    for y0, y1, e in layers_er: ykeys |= {y0, y1}
    for poly in polys:
        for p in poly: ykeys.add(p[1])
    xkeys = {xlo, xhi}
    for poly in polys:
        for p in poly: xkeys.add(p[0])
    # mask-related horizontal keys not needed (raster on cell centres)
    if mask_on:
        ykeys |= {mask_on[0], mask_on[0]+MASK_FLAT, mask_on[1], mask_on[1]+MASK_CU}
    ykeys = sorted(ykeys); xkeys = sorted(xkeys)
    cy = [p[1] for poly in polys for p in poly]; cxs = xs_all
    def nearx(x): return max(0.0, min(abs(x - v) for v in cxs))
    nx_near = lambda x: min(abs(x-v) for v in cxs) if (min(cxs) > x or x > max(cxs)) else 0.0
    ny_near = lambda y: 0.0 if min(cy) <= y <= max(cy) else min(abs(y-min(cy)), abs(y-max(cy)))
    # also grade near dielectric interfaces lightly
    x = grid1d(xkeys, hmin, grow, hmax, nx_near)
    y = grid1d(ykeys, hmin, grow, hmax, ny_near)
    NX, NY = len(x), len(y)
    xc = 0.5*(x[1:]+x[:-1]); yc = 0.5*(y[1:]+y[:-1])
    dx = np.diff(x); dy = np.diff(y)
    # cell permittivity eps[i,j]
    eps = np.ones((NX-1, NY-1))
    for y0, y1, e in layers_er:
        m = (yc > y0) & (yc < y1)
        eps[:, m] = e
    XC, YC = np.meshgrid(xc, yc, indexing='ij')
    def inpoly(poly, X, Y, tol=1e-9):
        # convex polygon, counter-clockwise; inclusive boundary
        P = np.array(poly); m = np.ones(X.shape, bool)
        for a, b in zip(P, np.roll(P, -1, axis=0)):
            cr = (b[0]-a[0])*(Y-a[1]) - (b[1]-a[1])*(X-a[0])
            m &= cr >= -tol*np.hypot(*(b-a))
        return m
    if mask_on:
        (ysurf, ytopcu) = mask_on     # laminate surface y, top of copper y
        # flat mask on laminate
        flat = (YC > ysurf) & (YC < ysurf + MASK_FLAT)
        # conformal: air cells within MASK_CU of copper (dilation, approximated by distance to polygon)
        conf = np.zeros_like(flat)
        for poly in polys:
            P = np.array(poly)
            # distance from cell centre to polygon (union of segments) via sampling
            seg = []
            for a, b in zip(P, np.roll(P, -1, axis=0)):
                t = np.linspace(0, 1, 40)[:, None]
                seg.append(a + (b-a)*t)
            S = np.vstack(seg)
            # restrict to a bounding region for speed
            bx0, bx1 = P[:, 0].min()-MASK_CU, P[:, 0].max()+MASK_CU
            by0, by1 = P[:, 1].min()-MASK_CU, P[:, 1].max()+MASK_CU
            ii = np.where((xc >= bx0) & (xc <= bx1))[0]; jj = np.where((yc >= by0) & (yc <= by1))[0]
            if len(ii) == 0 or len(jj) == 0: continue
            sub = np.meshgrid(xc[ii], yc[jj], indexing='ij')
            pts = np.c_[sub[0].ravel(), sub[1].ravel()]
            from scipy.spatial import cKDTree
            d, _ = cKDTree(S).query(pts)
            conf[np.ix_(ii, jj)] |= (d < MASK_CU).reshape(len(ii), len(jj))
        mk = (flat | conf)
        air = eps == 1.0
        eps[mk & air] = ER_MASK
    # conductor nodes
    fixed = np.zeros((NX, NY), bool); V = np.zeros((NX, NY))
    XN, YN = np.meshgrid(x, y, indexing='ij')
    for poly, v in zip(polys, volts):
        m = inpoly(poly, XN, YN, 1e-7)
        fixed |= m; V[m] = v
    fixed[:, 0] = True; fixed[:, -1] = True; fixed[0, :] = True; fixed[-1, :] = True
    # boundaries at 0 V except conductors already set (conductors do not touch boundaries)
    # edge coefficients
    # east edges: between node (i,j) and (i+1,j): length dx[i]; transverse dual height (dy[j-1]+dy[j])/2
    dyp = np.concatenate([[0], dy]); dym = np.concatenate([dy, [0]])  # for node j: below cell j-1, above cell j
    # eps_edge_x[i,j] = (eps[i,j-1]*dy[j-1] + eps[i,j]*dy[j])/(dy[j-1]+dy[j])
    epsp = np.pad(eps, ((0, 0), (1, 1)), constant_values=0)  # (NX-1, NY+1): index j -> cell j-1 below node j?
    # node j sits between cell j-1 (below) and j (above) -> epsp[:, j] is cell j-1, epsp[:, j+1] is cell j
    dypad = np.concatenate([[0], dy, [0]])
    below = epsp[:, 0:NY]; above = epsp[:, 1:NY+1]
    hb = dypad[0:NY]; ha = dypad[1:NY+1]
    cx_ = (below*hb + above*ha)/(hb+ha)*(0.5*(hb+ha))/dx[:, None]     # (NX-1, NY)
    # north edges: between (i,j) and (i,j+1): length dy[j]; transverse width (dx[i-1]+dx[i])/2
    epsq = np.pad(eps, ((1, 1), (0, 0)), constant_values=0)
    left = epsq[0:NX, :]; right = epsq[1:NX+1, :]
    dxpad = np.concatenate([[0], dx, [0]])
    wl = dxpad[0:NX][:, None]; wr = dxpad[1:NX+1][:, None]
    cy_ = (left*wl + right*wr)/(wl+wr)*(0.5*(wl+wr))/dy[None, :]      # (NX, NY-1)
    idx = np.arange(NX*NY).reshape(NX, NY)
    rows = []; cols = []; vals = []
    # build full Laplacian L (NX*NY)
    a = idx[:-1, :].ravel(); b = idx[1:, :].ravel(); c = cx_.ravel()
    a2 = idx[:, :-1].ravel(); b2 = idx[:, 1:].ravel(); c2 = cy_.ravel()
    A = np.concatenate([a, a2]); B = np.concatenate([b, b2]); Cc = np.concatenate([c, c2])
    Lm = sp.coo_matrix((np.concatenate([Cc, Cc, -Cc, -Cc]), (np.concatenate([A, B, A, B]), np.concatenate([A, B, B, A]))),
                       shape=(NX*NY, NX*NY)).tocsr()
    f = fixed.ravel(); v = V.ravel()
    free = ~f
    Lff = Lm[free][:, free]; Lfc = Lm[free][:, f]
    rhs = -Lfc @ v[f]
    sol = spl.spsolve(Lff.tocsc(), rhs)
    v2 = v.copy(); v2[free] = sol
    Eng = 0.5*(v2 @ (Lm @ v2))
    return Eng

def trap_poly(xc, ybot, t, wbase, trap=TRAP):
    wt = max(wbase - trap, 0.2*wbase)
    return [(xc - wbase/2, ybot), (xc + wbase/2, ybot), (xc + wt/2, ybot + t), (xc - wt/2, ybot + t)]

def _Z(E, E0, odd):
    return ETA0/(2*np.sqrt(E*E0)) if not odd else ETA0/np.sqrt(E*E0)

# ------------------------------------------------------------------ stackup -> geometry
from stackups import er_of, CU_OUT, CU_IN

def outer_layers(st, mask=True):
    """Return dielectric slabs bottom->top starting at In1 top surface (y=0 is In1 plane top)."""
    y = 0.0; slabs = []
    for k, t in reversed(st['top']):          # prepreg adjacent to In1 is last in listing
        slabs.append((y, y+t, er_of(k))); y += t
    return slabs, y                            # y = copper bottom level

def outer(st, widths, gaps=None, diff=False, mask=True, hmin=0.004, trap=TRAP, top_air=1.2):
    """Microstrip on top layer. widths: width (single) or width of each of the pair; gap edge-to-edge."""
    slabs, ysurf = outer_layers(st)
    ytop = ysurf + CU_OUT
    slabs = slabs + [(ysurf, ysurf + top_air, 1.0)]
    def run(polys, volts, ma=mask, layers=slabs):
        return solve(layers, polys, volts, (ysurf, ytop) if ma else None, hmin=hmin)
    def run0(polys, volts):
        L0 = [(a, b, 1.0) for a, b, e in slabs]
        return solve(L0, polys, volts, None, hmin=hmin)
    if not diff:
        p = [trap_poly(0, ysurf, CU_OUT, widths, trap)]
        E = run(p, [1.0]); E0 = run0(p, [1.0])
        return _Z(E, E0, False)
    w = widths; g = gaps
    p = [trap_poly(-(g+w)/2, ysurf, CU_OUT, w, trap), trap_poly((g+w)/2, ysurf, CU_OUT, w, trap)]
    E = run(p, [1.0, -1.0]); E0 = run0(p, [1.0, -1.0])
    return 2*_Z(E, E0, True)

def inner_layers(st):
    """Stripline slabs for In2 (L3): plane L2 bottom surface above, plane L4 top surface below.
    y=0 at bottom of L3 copper... returns slabs bottom->top, ybot of copper, planes span."""
    below = []; y = 0.0
    # from L4 plane top surface going up to L3 copper bottom: mid stack listed L3->L4, so reverse
    for k, t in reversed(st['mid']):
        below.append((y, y+t, er_of(k))); y += t
    ycu0 = y; ycu1 = y + CU_IN
    above = []; y = ycu1
    above.append((y, y + st['core12'], ER_CORE)); y += st['core12']
    return below + [(ycu0, ycu1, ER_CORE)] + above, ycu0, ycu1

ER_CORE = 4.6
def inner(st, widths, gaps=None, diff=False, hmin=0.004, trap=TRAP):
    slabs, y0, y1 = inner_layers(st)
    # dielectric around trace: gap region at copper level uses average -> use the prepreg below/core above split:
    # copper layer level is filled with resin (core-side laminate above copper layer? use Er of the prepreg below, the
    # resin that fills the etched gaps flows from the prepreg).
    slabs = [(a, b, e) for a, b, e in slabs]
    # replace the (y0,y1) slab Er by the prepreg Er below (gap fill)
    ek = er_of(st['mid'][-1][0]) if True else ER_CORE
    slabs = [(a, b, (ek if (abs(a-y0) < 1e-9 and abs(b-y1) < 1e-9) else e)) for a, b, e in slabs]
    def run(polys, volts, L=slabs): return solve(L, polys, volts, None, hmin=hmin)
    L0 = [(a, b, 1.0) for a, b, e in slabs]
    if not diff:
        p = [trap_poly(0, y0, CU_IN, widths, trap)]
        return _Z(run(p, [1.0]), run(p, [1.0], L0), False)
    w = widths; g = gaps
    p = [trap_poly(-(g+w)/2, y0, CU_IN, w, trap), trap_poly((g+w)/2, y0, CU_IN, w, trap)]
    return 2*_Z(run(p, [1.0, -1.0]), run(p, [1.0, -1.0], L0), True)
