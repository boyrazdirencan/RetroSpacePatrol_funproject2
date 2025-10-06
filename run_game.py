#!/usr/bin/env python3
"""
Launch script for Retro Space Patrol
"""

import subprocess
import sys

def main():
    try:
        # Try to run the main game
        subprocess.run([sys.executable, "1.py"], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Error running the game: {e}")
        sys.exit(1)
    except FileNotFoundError:
        print("Main game file '1.py' not found!")
        sys.exit(1)

if __name__ == "__main__":
    main()