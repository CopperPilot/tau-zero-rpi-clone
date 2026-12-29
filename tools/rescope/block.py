"""Heat conduction in the whole board as a block: every copper layer and several layers inside each laminate, on one rectangular grid.

The laminate carries heat in all directions here, and the copper of every net carries it, unlike in the mesh of necks.py. The outer copper layers have no
laminate between their tracks. Solved with conjugate gradients and an aggregation multigrid (K-cycle, Notay 2010)."""
import numpy as np
from scipy.sparse import coo_matrix, csr_matrix, diags
from scipy.sparse.csgraph import connected_components
from scipy.sparse.linalg import splu

THIN, THICK = [1 / 3] * 3, [.08, .17, .25, .25, .17, .08]       # layers inside a laminate up to 0.2 mm and in a thicker one, as shares


class Multigrid:
    """Solves a x = b for a symmetric matrix whose links are all <= 0."""

    def __init__(self, a, least=20000):
        self.levels, seed = [], np.random.default_rng(0)
        while a.shape[0] > least:
            # Each node joins its strongest neighbour. A little noise keeps equal neighbours from forming long chains
            pull = a.tocoo()
            on = pull.row != pull.col
            row, col, w = pull.row[on], pull.col[on], -pull.data[on]
            noise = seed.random(a.shape[0])
            w = w * (1 + .3 * noise[row] * noise[col])
            best = np.zeros(a.shape[0])
            np.maximum.at(best, row, w)
            top = w >= best[row]
            count, into = connected_components(coo_matrix((np.ones(top.sum()), (row[top], col[top])), shape=a.shape), directed=False)
            p = csr_matrix((np.ones(len(into)), into, np.arange(len(into) + 1)), shape=(len(into), count))
            m = (p.T.tocsr() @ (a @ p)).tocsr()
            self.levels.append((a, .8 / a.diagonal(), into))
            if m.shape[0] > .8 * a.shape[0]:
                raise ValueError("the grid does not coarsen")
            a = m
        self.last, self.a = splu(a.tocsc()), a

    def cycle(self, b, k=0):
        if k == len(self.levels):
            return self.last.solve(b)
        a, step, into = self.levels[k]
        x = step * b
        rest = np.bincount(into, b - a @ x)
        x += self.inner(rest, k + 1)[into]
        return x + step * (b - a @ x)

    def inner(self, b, k):
        """Two steps of conjugate gradients on a coarse level."""
        c = self.cycle(b, k)
        if k == len(self.levels):
            return c
        a = self.levels[k][0]
        v = a @ c
        one, two = c @ v, c @ b
        rest = b - two / one * v
        if np.linalg.norm(rest) < .25 * np.linalg.norm(b):
            return two / one * c
        d = self.cycle(rest, k)
        w = a @ d
        cross, last = d @ v, d @ rest
        size = d @ w - cross ** 2 / one
        return (two / one - cross * last / (one * size)) * c + last / size * d

    def solve(self, b, start=None, tol=1e-6, steps=400):
        a = self.levels[0][0] if self.levels else self.a
        x, p = np.zeros(len(b)) if start is None else start.copy(), None
        rest = b - a @ x
        if np.linalg.norm(rest) < tol * np.linalg.norm(b):
            return x
        for _ in range(steps):
            z = self.cycle(rest)
            if p is not None:
                z -= (z @ q) / (p @ q) * p
            p = z
            q = a @ p
            t = (p @ rest) / (p @ q)
            x += t * p
            rest -= t * q
            if np.linalg.norm(rest) < tol * np.linalg.norm(b):
                return x
        raise ValueError("the temperatures do not converge")


class Block:
    """xs, ys: edges of the cells in mm. copper: [bool (y, x)] of each copper layer, thick: its mm, gaps: mm of laminate between them. air: W/(mm2 K) of
    both faces. inside: cells that belong to the board. barrels: [(upper copper layer, rows, columns, W/K to the next one)]."""

    def __init__(self, xs, ys, copper, thick, gaps, air, inside, barrels=(), metal=.37, laminate=.23e-3):
        dx, dy = np.diff(xs), np.diff(ys)
        self.area, self.shape, self.size = np.outer(dy, dx), inside.shape, inside.size
        layers, self.at = [], []
        for k, mask in enumerate(copper):
            self.at.append(len(layers))
            layers.append((thick[k], mask, 1e-9 if k in (0, len(copper) - 1) else laminate))
            if k < len(gaps):
                layers += [(gaps[k] * share, None, laminate) for share in (THIN if gaps[k] < .2 else THICK)]
        index, links = np.arange(self.size).reshape(self.shape), []

        def join(a, b, g, on):
            links.append((a[on], b[on], g[on]))

        half = []
        for i, (t, mask, between) in enumerate(layers):
            sheet = np.full(self.shape, t * between) if mask is None else np.where(mask, t * metal, t * between)
            for along, across, cut in ((dx[None], dy[:, None], (slice(None), slice(1, None), slice(None, -1))), (dy[:, None], dx[None], (None, slice(1, None), slice(None, -1)))):
                r = along / sheet / across / 2
                one, two = ((cut[0], cut[1]), (cut[0], cut[2])) if cut[0] is not None else (cut[1], cut[2])
                join(i * self.size + index[one], i * self.size + index[two], 1 / (r[one] + r[two]), inside[one] & inside[two])
            half.append(np.full(self.shape, t / 2 / laminate) if mask is None else np.where(mask, 0, t / 2 / laminate))
        for i in range(len(layers) - 1):
            join(i * self.size + index, (i + 1) * self.size + index, self.area / (half[i] + half[i + 1]), inside)
        for k, rows, cols, g in barrels:
            cells = index[rows, cols]
            links.append((self.at[k] * self.size + cells, self.at[k + 1] * self.size + cells, np.full(len(cells), g / len(cells))))
        a, b, g = (np.concatenate(x) for x in zip(*links))
        del links, half
        self.live = np.tile(inside.ravel(), len(layers))
        new = np.cumsum(self.live) - 1
        n = int(self.live.sum())
        out = np.zeros(len(self.live))
        out[:self.size] += air * self.area.ravel()
        out[-self.size:] += air * self.area.ravel()
        self.out, self.last = out[self.live], None
        k = coo_matrix((-g, (new[a], new[b])), shape=(n, n)).tocsr()
        k = k + k.T
        self.solver = Multigrid((k + diags(self.out - np.asarray(k.sum(1)).ravel())).tocsr())

    def rise(self, heat):
        """[K over the air of each cell] of each copper layer, from the W per cell of each. NaN outside the board."""
        q = np.zeros(len(self.live))
        for at, watts in zip(self.at, heat, strict=True):
            q[at * self.size:][:self.size] = watts.ravel()
        if q[~self.live].any():
            raise ValueError("heat outside the board")
        x = self.last = self.solver.solve(q[self.live], self.last)      # the last solution is a good start for a similar load
        if abs(self.out @ x / q.sum() - 1) > 1e-4:
            raise ValueError("heat balance failed")
        t = np.full(len(self.live), np.nan)
        t[self.live] = x
        return [t[at * self.size:][:self.size].reshape(self.shape) for at in self.at]
