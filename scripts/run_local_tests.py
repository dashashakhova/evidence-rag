"""Run this repository's plain test functions and unittest cases without pytest.
Only the existing tmp_path fixture is provided. If a new fixture appears, fail.
For the official Colab run use pytest.
"""
import inspect,sys,tempfile,unittest,importlib.util,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts'),str(ROOT/'tests')]
def main():
    success=fail=0
    for p in sorted((ROOT/'tests').glob('test_*.py')):
        spec=importlib.util.spec_from_file_location(p.stem,p)
        module=importlib.util.module_from_spec(spec);sys.modules[p.stem]=module;spec.loader.exec_module(module)
        suite=unittest.defaultTestLoader.loadTestsFromModule(module)
        if suite.countTestCases():
            result=unittest.TextTestRunner(verbosity=2).run(suite)
            success+=result.testsRun-len(result.failures)-len(result.errors);fail+=len(result.failures)+len(result.errors)
        for name,fn in inspect.getmembers(module,inspect.isfunction):
            if not name.startswith('test_'):continue
            try:
                params=list(inspect.signature(fn).parameters)
                if params==['tmp_path']:
                    with tempfile.TemporaryDirectory() as d:fn(Path(d))
                elif not params:fn()
                else:raise RuntimeError('Unknown test fixture: '+str(params))
                print('PASS',p.stem,name);success+=1
            except Exception:
                print('FAIL',p.stem,name);traceback.print_exc();fail+=1
    print(f'{success} passed, {fail} failed (stdlib direct runner, not pytest)')
    return bool(fail)
if __name__=='__main__':sys.exit(main())
