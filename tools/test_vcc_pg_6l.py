"""VCC_PG, U1.D7, on the board: the condition of waiver drafts B16a (C12 without a via) and B16b (C43 without a local route)."""
from rea_hardware import routing, sexpr as sx
from rescope import pdn
from rescope.control_paths import BOARD


def test_vcc_pg_of_this_board():
    root = sx.load(BOARD)
    z, hz, mm, wrong = pdn.vcc_pg(routing.load(BOARD, BOARD.with_suffix(".kicad_pro")), root, pdn.planes(root), pdn.values(root))
    assert not wrong, wrong
    assert z > 0 and 1e6 <= hz <= 2.01e7 and mm <= pdn.PG_CAP_MM
