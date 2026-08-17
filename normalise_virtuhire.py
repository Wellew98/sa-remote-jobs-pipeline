"""
Thin wrapper: normalises source='virtuhire' via normalise_jobs.py.
Kept so update_pipeline.py and existing workflows don't break.
"""
import os, sys

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    script = os.path.join(here, "normalise_jobs.py")
    os.system(f'"{sys.executable}" "{script}" --source virtuhire ' + " ".join(sys.argv[1:]))
