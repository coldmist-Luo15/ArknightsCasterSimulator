"""Prove the lead case after one extra deployment."""
from late_handoff import evaluate
import sys
for choice in sys.argv[1:]:
 v=evaluate((choice,"endurance",1787257439,1190258882))
 print(choice,v["k"],v["f"],v["loss"],flush=True)
