from pinned_inputs import warm
warm()
from observed_timeline import tables
from arkengine.caster_catalog import caster_loadout_options
catalog = caster_loadout_options(tables)
for uid in ("char_377_gdglow","char_4133_logos","char_4141_marcil","char_1038_whitw2","char_1046_sbell2","char_4229_aphris","char_213_mostma","char_4204_mantra"):
    row = catalog[uid]
    print(uid, {key: info["id"] for key,info in row["modules"].items()})
