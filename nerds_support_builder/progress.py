import sys, os, time

class Progress:
    def __init__(self, verbose=False):
        self.verbose = verbose
        self.single_line = sys.stdout.isatty()

    def step(self, pct, msg):
        pct = max(0, min(100, int(pct)))
        if self.single_line and not self.verbose:
            bar_len = 30
            filled = int((pct/100)*bar_len)
            bar = "#"*filled + "-"*(bar_len-filled)
            sys.stdout.write(f"\r[{bar}] {pct}%")
            sys.stdout.flush()
            if pct == 100:
                sys.stdout.write("\n")
        else:
            print(f"Progress {pct}% – {msg}")

