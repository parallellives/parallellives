"""python build.py [names...]   builds props into assets/props (all when no name is given)"""
import sys, os, traceback, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib, importlib
REG = {}
def prop(f): REG[f.__name__] = f; return f
lib.prop = prop
for m in ('street', 'interior', 'plants', 'trees', 'birds'):
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), m+'.py')): importlib.import_module(m)
if __name__ == '__main__':
    names = sys.argv[1:] or list(REG); bad = []
    for n in names:
        lib.reset(); lib.rng.seed(n); random.seed(n)
        try: REG[n]()
        except Exception: traceback.print_exc(); bad.append(n)
    if bad: print('FAILED', bad); sys.exit(1)
