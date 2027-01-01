"""Two small props for the lifeboat story: seven tin cups in a row, and a crew list with six names on it."""
from world import *
def cups(o):
    r = P_('cups'); tin = mat('tin', (.42, .44, .47), .35, .85); wa = mat('cupwater', (.05, .11, .15), .08, coat=.8); n = o.get('count', 7)
    box(1.15, .26, .03, wood(), parent=r, loc=(0, 0, .0))
    for i in range(n):
        x = (i-(n-1)/2)*.135; lathe([(.055, .03), (.066, .15), (.060, .15), (.050, .045)], 24, tin, cap=False, parent=r, loc=(x, 0, 0)); cyl(.058, .004, wa, 24, parent=r, loc=(x, 0, .115))
    return r
def crewlist(o):
    r = P_('crewlist'); box(.9, .6, .03, wood(), parent=r); ink = mat('ink', (.05, .028, .015), .9); rng = np.random.default_rng(3)
    box(.40, .52, .006, mat('page', (.55, .48, .34), .9, col2=(.47, .40, .28), scale=6), bevel=0, parent=r, loc=(0, 0, .032))
    for i in range(6):      # six names, as handwriting nobody can read
        y = .19-i*.076; L = rng.uniform(.20, .29); xs = np.linspace(-.13, -.13+L, 34); cyl(.006, .003, ink, 10, parent=r, loc=(-.165, y, .040))
        tube([(x, y+.011*sin(j*1.7+i)*(1+.5*sin(j*.6+i*2)), .0415) for j, x in enumerate(xs)], .0032, ink, 5, parent=r)
    return r
PROPS['cups'] = cups; PROPS['crewlist'] = crewlist
LOOKS['scientist'] = dict(coat=(.10, .11, .15), legs=(.020, .022, .030), hair=(.16, .085, .03))      # this video only: the fourth friend in a grey jacket, so no two look like twins
