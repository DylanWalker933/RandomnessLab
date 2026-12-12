"""One UTF-8 JSON object per line. Keep stdout exclusive to the protocol."""
from multiprocessing import freeze_support
import os

if __name__ == '__main__':
    freeze_support()
    for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
        os.environ[key] = '1'
    from rnglab.desktop import serve
    serve()
