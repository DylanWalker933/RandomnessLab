"""One UTF-8 JSON object per line. Keep stdout exclusive to the protocol."""
from multiprocessing import freeze_support
import os
import sys

if __name__ == '__main__':
    freeze_support()
    for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
        os.environ[key] = '1'
    if sys.argv[1:2] == ['--batch']:
        from rnglab.batch import main
        main(sys.argv[2:])
    else:
        from rnglab.desktop import serve
        serve()
