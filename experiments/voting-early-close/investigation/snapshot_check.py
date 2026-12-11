import copy, sys
from nandatown.sim import engine
orig = engine.Engine.emit
def emit(self, observer, kind, subject, detail=None):
    return orig(self, observer, kind, subject, copy.deepcopy(detail))
engine.Engine.emit = emit
from nandatown.cli import main
sys.exit(main(["run", sys.argv[1], "--out", sys.argv[2]]))
