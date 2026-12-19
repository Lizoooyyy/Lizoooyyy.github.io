from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parent)
from evaluate import checks,extraction,evaluate
from extra import extra

if __name__ == '__main__':
    checks()
    extraction()
    extra()
    evaluate()
