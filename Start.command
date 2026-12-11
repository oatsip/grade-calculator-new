#!/bin/bash
set -e
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
if ! .venv/bin/python -c 'import streamlit, matplotlib; assert streamlit.__version__ == "1.50.0" and matplotlib.__version__ == "3.9.4"' 2>/dev/null; then
  .venv/bin/python -m pip install -r requirements.txt
fi
exec .venv/bin/python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8514 --server.headless false --browser.gatherUsageStats false
