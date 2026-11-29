"""Export the actual V079 candidate pool and module-dependent panels for this search."""
import re
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parents[1]))
from arkengine.caster_catalog import caster_catalog, resolve_caster_loadout
from arkengine.opening_scene import PinnedTables


ROLES = {
    "杜林": "10 费，无主动技能。受到法术伤害时有 50% 概率闪避，可在需要改变敌人选靶时临时上场。",
    "GALLUS²": "廉价挂减抗，短时轮流标记敌人，仍占一个编队名额。",
    "雪绒": "射程内对空法术脆弱，与多名对空输出共享收益。S2 的起手目标是地面敌人。",
    "蜜蜡": "高台自疗承伤，方尖碑临时挡地面敌人。",
    "和弦": "地面减速和阻挡配合。S2 水域及其主弹都受地面或阻挡条件限制。",
    "伊芙利特": "直线减抗。S2 可打飞机，S3 持续伤害只对地，选位取决于敌人能在直线上停多久。",
    "谬因": "直线群伤、折射和友军固定法穿。队友能给 S2 转向，S3 要靠自己的中继器延长并强化射线。",
    "莫斯提马": "缓速延长打击时间，提供术师自然回技。SPC-Y 降费并带全场减速，SPC-X 偏向回转。",
    "艾雅法拉": "CCR-X 满潜三级模组的术师攻击加成在编队生效。S2 减抗清杂，S3 对付同时进圈的多靶。",
    "刻俄柏": "按目标防御产生额外法伤。S2 追高防，S3 转物理、优先低防并施加沉默，可针对高抗低甲飞机。",
    "霍尔海雅": "对空攻击加成、沉默与浮空。改变寒霜免疫词条会改变沉默的价值。",
    "逻各斯": "逐目标减抗、追加法伤和多目标输出。Δ 模组提供凋亡积累，可为妮芙创造爆发窗口。",
    "夕": "群法、召唤阻挡。可部署地面决定小自在是否能接敌。",
    "玛露西尔": "魔力可跨离场回补，S1 兼顾治疗，S3 顺朝向定点爆破，适合预判集群。",
    "异客": "连锁兼停顿，可存雷暴按当前生命最高的敌人选中心；高血单位可能把落点引离主群。",
    "卡涅利安": "高台承伤、开技自疗。S2 满蓄连续束缚，S3 靠持续命中同一批敌人叠伤。",
    "林": "挡单次伤害、受击回技或碎盾反击，S2 保护队友，S3 适合敌人密集时承伤输出。",
    "圣聆初雪": "常态积雪管地面，S3 群攻兼顾空地、诱导可作用目标，致命伤保命一次。",
    "澄闪": "S3 全图单元支援，无需为不同路线各占高台。FUN-Y 强化固定法穿。",
    "荒芜拉普兰德": "S1 跨图打静止靶，本图有三架长期待机寒霜；S3 全图狼群、减速、恐惧。",
    "黑键": "空档储能后集火。S3 只选精英或领袖，使用前需查敌方等级标签。",
    "维伊": "储能、转置和战痕分流。S3 弹跳适合多个高价值目标在附近出现。",
    "妮芙": "S2 双段伤害兼恐惧，S3 在目标凋亡爆发期间转元素伤害，队友的凋亡覆盖很重要。",
    "烛煌": "灼燃联动、全场爆发回调和一次次倒地恢复；S3 弹药受全场灼燃爆发影响。",
    "真言": "麻痹打断与元素输出。S3 从范围内友军开技获得层数，需考虑队伍开技频率。",
    "死芒": "击杀转仆役，处理纯术队地面阻挡。S2 睡眠会影响队友的选靶。",
    "夜魔": "S1 输出时治疗队友，S2 的真实伤害看移动距离，长时间静止的寒霜不利于 S2。",
}


def clean(value):
    return re.sub(r'<(?:[@$][^>]*|/)>', '', value or '').replace('\\n', ' ').replace('\n', ' ').replace('|', '／')


def describe(row):
    board = {b['key'].lower(): b['value'] for b in row['blackboard']}
    def fill(match):
        sign, key, percent = match.groups()
        if key.lower() not in board:
            return match.group()
        value = board[key.lower()] * (-1 if sign else 1)
        return f'{value * 100:g}%' if percent and '%' in percent else f'{value:g}'
    return re.sub(r'\{(-?)([^}:]+)(:[^}]+)?\}', fill, clean(row['description']))


def main():
    tables = PinnedTables()
    roster = caster_catalog(tables)['operators']
    count = sum(len(op['skills']) for op in roster)
    lines = ['# 全息 H5-1 术师候选', '',
        f'国服 V079，目录共 {len(roster)} 名干员、{count} 个可选技能。面板取满潜、满级、满信赖和常规模组三级，未计天赋、技能和关卡词条。攻速列为面板攻速，基础间隔以秒计。技能列的技力取表中初始值和消耗，部署天赋、魔力、弹药及阻回另算。目录可选范围和整队可模拟范围需分别核验。','']
    for op in roster:
        lines.extend([f"## {op['name']}", '', ROLES[op['name']], '',
            '| 模组 | 费用 | 攻击 | 攻速 | 基础间隔 | 生命 | 防御 | 法抗 |',
            '|---|---:|---:|---:|---:|---:|---:|---:|'])
        for mod in op['modules'] or [dict(id=None, branch='无')]:
            card = resolve_caster_loadout(tables,op['id'],op['skills'][0]['slot'] if op['skills'] else None,mod['id'])
            p = card['panel_attributes']
            lines.append('| ' + mod['branch'] + ' | ' + ' | '.join(f'{p[k]:g}' for k in ('cost','atk','attackSpeed','baseAttackTime','maxHp','def','magicResistance')) + ' |')
        if op['skills']:
            lines.extend(['','| 技能 | 初始／消耗 | 满级效果 |','|---|---:|---|'])
        for sk in op['skills']:
            row=tables.read('excel/skill_table.json')[sk['id']]['levels'][sk['max_level']-1]
            sp=row['spData']
            lines.append(f"| S{sk['slot']} {sk['name']} | {sp['initSp']}／{sp['spCost']} | {describe(row)} |")
        lines.append('')
    (OUT / '术师候选.md').write_text('\n'.join(lines), encoding='utf-8')
    print(len(roster),count)

if __name__ == '__main__':
    main()
