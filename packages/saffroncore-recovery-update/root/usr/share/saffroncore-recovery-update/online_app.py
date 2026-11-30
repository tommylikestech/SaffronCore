#!/usr/bin/python3
import sys
from update_app import Update
if __name__ == '__main__':
    sys.argv.append('--online')
    Update().run([sys.argv[0]])
