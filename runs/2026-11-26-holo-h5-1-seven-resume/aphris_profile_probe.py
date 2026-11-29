from pinned_inputs import warm
warm()
from observed_timeline import tables
sk=tables.read("excel/skill_table.json")
for u,n in (("aphris",2),("aphris",3),("mostma",3),("logos",2),("logos",3)):
 row=sk[f"skchr_{u}_{n}"]["levels"][-1]
 print(u,n,row["duration"],row["spData"],row["blackboard"])
