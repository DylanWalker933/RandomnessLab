from multiprocessing import freeze_support
import os
import sys


if __name__ == "__main__":
    freeze_support()
    for variable in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[variable] = "1"

    if sys.argv[1:2] == ["--batch"]:
        from rnglab.batch import main

        main(sys.argv[2:])
    else:
        from rnglab.gui import main

        main()
