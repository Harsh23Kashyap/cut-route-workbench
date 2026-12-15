# Publication environment

First CI run49448457821 atacc1a62 failed during Python setup: Ubuntu26.04 had no requested Python3.9 binary. No dependencies, source experiment or Pages deployment ran.

The corrected workflow pins Ubuntu22.04 and Python3.9.25. The official actions/python-versions manifest was checked for python-3.9.25-linux-22.04-x64.tar.gz before changing the runner. Scientific and website files are unchanged. First failure remains recorded; no experiment was restarted to select a favorable result.
