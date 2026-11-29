"""Independent, bounded H9-6 opening search; explicitly not a full-game emulator.

Unknown later mechanisms cause a coverage stop, never an invented victory.
Coordinates: game x=column, y=row upwards; JSON map rows are top-to-bottom.
"""
import argparse
import copy
from dataclasses import dataclass
import hashlib
import heapq
import json
import math
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
LEVEL = json.loads((HERE / 'input/level.json').read_text(encoding='utf-8'))
RANGES = json.loads((HERE / 'input/ranges.json').read_text(encoding='utf-8'))
ROSTER = json.loads((HERE / 'request.json').read_text(encoding='utf-8'))['roster']
ENEMIES = {e['key']: e for e in json.loads((HERE / 'input/enemies.json').read_text(encoding='utf-8'))}
PILLARS = {(t['position']['col'], t['position']['row']) for t in LEVEL['predefines']['tokenInsts']}
GRID = [[LEVEL['mapData']['tiles'][i] for i in row] for row in reversed(LEVEL['mapData']['map'])]
DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]
NEIGHBORS = [(0, 1), (1, 0), (0, -1), (-1, 0)]  # Wang tie order.
COVERED = {'dusbr', 'duhond', 'dubow', 'dumage', 'duphlx', 'dushld'}


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def point(p):
    return p['col'], p['row']


def dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def tile(p):
    x, y = p
    return GRID[y][x] if 0 <= x < 12 and 0 <= y < 9 else None


def walkable(p):
    t = tile(p)
    return t is not None and t['passableMask'] == 'ALL' and p not in PILLARS


def near_pillar(p):
    return any(abs(p[0]-x)+abs(p[1]-y) == 1 for x, y in PILLARS)


def pathfind(start, end, diagonal=True):
    """8-way A* without corner cutting; steering is an explicit approximation."""
    queue = [(dist(start, end), 0.0, start)]
    cost, parent = {start: 0.0}, {}
    while queue:
        _, g, p = heapq.heappop(queue)
        if g > cost[p] + 1e-9:
            continue
        if p == end:
            out = [p]
            while p != start:
                p = parent[p]
                out.append(p)
            return out[::-1]
        dirs = DIRS + ([(1, 1), (-1, 1), (1, -1), (-1, -1)] if diagonal else [])
        for dx, dy in dirs:
            q = p[0] + dx, p[1] + dy
            if not walkable(q):
                continue
            if dx and dy and (not walkable((p[0]+dx, p[1])) or not walkable((p[0], p[1]+dy))):
                continue
            ng = g + math.hypot(dx, dy)
            if ng + 1e-9 < cost.get(q, math.inf):
                cost[q], parent[q] = ng, p
                heapq.heappush(queue, (ng + dist(q, end), ng, q))
    raise ValueError(f'No route {start}->{end}')


def route_points(index, diagonal=True):
    r = LEVEL['routes'][index]
    previous = point(r['startPosition'])
    out = [(previous, 0.0)]
    checkpoints = (r.get('checkpoints') or []) + [{'type': 'MOVE', 'position': r['endPosition']}]
    for cp in checkpoints:
        if cp['type'] == 'MOVE':
            dest = point(cp['position'])
            out.extend((p, 0.0) for p in pathfind(previous, dest, diagonal)[1:])
            previous = dest
        elif cp['type'] == 'WAIT_FOR_SECONDS':
            out.append((previous, cp['time']))
        else:
            raise ValueError('Unsupported checkpoint ' + cp['type'])
    return out


def schedule():
    """Fragments advance after last scheduled action; waves remain relative."""
    out, fragments = [], []
    for wi, w in enumerate(LEVEL['waves']):
        t = w['preDelay']
        for fi, f in enumerate(w['fragments']):
            t += f['preDelay']
            end = t
            fragments.append({'wave': wi, 'fragment': fi, 'relative_start': t})
            for a in f['actions']:
                assert not a['blockFragment'] and not a.get('hiddenGroup')
                for i in range(a['count']):
                    at = t + a['preDelay'] + i * a['interval']
                    end = max(end, at)
                    if a['actionType'] == 'SPAWN':
                        out.append(dict(wave=wi, fragment=fi, t=at, key=a['key'], route=a['routeIndex']))
            t = end
    return sorted(out, key=lambda x: (x['wave'], x['t'], x['route'])), fragments


SCHEDULE, FRAGMENTS = schedule()
PATHS = {i: route_points(i) for i, r in enumerate(LEVEL['routes']) if r and r.get('motionMode') == 'WALK'}


def range_cells(origin, rid, direction=0):
    dx, dy = DIRS[direction]
    return {(origin[0]+g['col']*dx-g['row']*dy,
             origin[1]+g['col']*dy+g['row']*dx) for g in RANGES[rid]['grids']}


def in_range(p, cells, radius):
    for x, y in cells:
        if max(abs(p[0]-x)-0.5, 0)**2 + max(abs(p[1]-y)-0.5, 0)**2 <= radius**2 + 1e-9:
            return True
    return False


@dataclass
class Enemy:
    uid: int
    key: str
    route: int
    pos: tuple
    hp: float
    cursor: int = 1
    wait_until: float = 0
    attack_at: float = 0
    slow_until: float = 0
    blocked: bool = False
    alive: bool = True

    @property
    def kind(self):
        return self.key.split('_')[2]

    @property
    def stats(self):
        return ENEMIES[self.key]['attributes']

    def remaining(self):
        path = PATHS[self.route]
        if self.cursor >= len(path):
            return 0
        return dist(self.pos, path[self.cursor][0]) + sum(dist(path[i-1][0], path[i][0]) for i in range(self.cursor+1, len(path)))


class Simulation:
    def __init__(self, config, dt=0.1, radius=0.1, first_hit=0.3, record=False, replay=None, *, exploratory=False):
        if not exploratory:
            raise RuntimeError('Strict simulation is unavailable: this opening model contains unverified mechanics. See mechanics/h9-6.json. Set exploratory=True only for hypothesis experiments.')
        self.cfg, self.dt, self.radius, self.first_hit = config, dt, radius, first_hit
        self.record, self.events, self.actions = record, [], []
        self.t, self.dp, self.kill, self.leak = 0.0, 10.0, 0, 0
        self.enemies, self.units, self.stones, self.pending = [], {}, {}, []
        self.stock, self.ammo, self.stone_at = 7, 0, 0.0
        self.wactive = False
        self.spawn_index = 0
        self.failure, self.coverage = None, None
        self.sequence = 0
        self.replay = replay
        self.replay_index = 0
        self.rng = random.Random(config.get('rng_seed', 0))

    def log(self, kind, **data):
        if self.record:
            self.events.append(dict(t=round(self.t, 4), seq=len(self.events), event=kind, **data))

    def action(self, kind, **data):
        self.actions.append(dict(t=round(self.t, 4), action=kind, **data))
        self.log('action', action=kind, **data)

    def delay(self, seconds, kind, data):
        self.sequence += 1
        heapq.heappush(self.pending, (self.t+seconds, self.sequence, kind, data))

    def deploy(self, name):
        cost = ROSTER[name]['stats']['cost']
        if self.dp+1e-8 < cost or name in self.units:
            return False
        p = tuple(self.cfg[name])
        assert tile(p)['buildableType'] == ('RANGED' if name == 'wang' else 'MELEE')
        assert p not in PILLARS and not near_pillar(p), 'Restricted opening search excludes pillar interactions'
        self.dp -= cost
        self.units[name] = dict(pos=p, hp=ROSTER[name]['stats']['maxHp'], sp=38.0 if name == 'wang' else 10.0,
                                deployed=self.t, attack_at=self.t+1, mode='normal', until=0, heal_at=0)
        self.action('deploy', operator=name, position=p, direction=self.cfg[name+'_dir'], dp=round(self.dp, 3))
        return True

    def transform(self, mode, manual=False):
        u = self.units['makoto']
        if mode == 'thanatos':
            u['until'] = self.t + 20
            u['sp'] = 0
        u['mode'], u['hp'] = mode, ROSTER['makoto']['stats']['maxHp']*1.4*1.2
        u['attack_at'], u['heal_at'] = self.t+self.cfg.get('switch_delay', 1.0), self.t+0.5
        for e in self.enemies:
            if e.alive and in_range(e.pos, range_cells(u['pos'], 'x-1'), self.radius):
                e.slow_until = self.t+10
        if manual:
            self.action('makoto_s3' if mode == 'thanatos' else 'makoto_heal')
        self.log('transform', mode=mode, hp=u['hp'], ends=u['until'])

    def hurt_unit(self, name, amount, source):
        u = self.units.get(name)
        if not u:
            return
        u['hp'] -= amount
        self.log('unit_damage', target=name, source=source, damage=round(amount, 3), hp=round(u['hp'], 3))
        if u['hp'] <= 0:
            if name == 'makoto' and u['mode'] != 'orpheus':
                self.transform('thanatos' if u['mode']=='normal' else 'orpheus')
            else:
                self.failure = dict(reason='operator_defeated', operator=name, t=self.t, source=source)

    def enemy_def(self, e):
        value = e.stats['def']
        if e.kind == 'duphlx':
            value += 200*sum(o.alive and o is not e and o.kind=='duphlx' and dist(o.pos,e.pos)<=1.5 for o in self.enemies)
        return value

    def damage(self, e, attack, kind, source, penetration=0):
        if not e.alive:
            return
        bb = {v['key']: v['value'] for v in (ENEMIES[e.key].get('talentBlackboard') or [])}
        mr = e.stats['magicResistance'] + bb.get('refracting.magic_resistance', 0)
        physical = max(attack*0.05, attack-self.enemy_def(e))
        magical = attack*max(0.05, 1-max(0, mr-penetration)/100)
        amount = {'physical': physical, 'magical': magical, 'weak': max(physical, magical), 'true': attack}[kind]
        e.hp -= amount
        self.log('enemy_damage', target=e.uid, source=source, type=kind, damage=round(amount, 3), hp=round(e.hp, 3))
        if e.hp <= 1e-7:
            e.alive = False
            self.kill += 1
            self.log('kill', target=e.uid, key=e.key, kills=self.kill)

    def can_stone(self, p, existing=None, follow=False):
        t = tile(p)
        stones = self.stones if existing is None else existing
        if t is None or p in stones or p in PILLARS or (not follow and near_pillar(p)) or any(p==u['pos'] for u in self.units.values()):
            return False
        if follow:
            return t['buildableType'] in ('MELEE', 'RANGED') or (t['heightType']=='LOWLAND' and t['tileKey'] not in ('tile_start', 'tile_end'))
        if t['buildableType'] not in ('MELEE', 'RANGED'):
            return False
        occupied = any(e.alive and (math.floor(e.pos[0]+0.5), math.floor(e.pos[1]+0.5))==p for e in self.enemies)
        allowed = self.wactive and in_range(p, range_cells(self.units['wang']['pos'], '4-12', self.cfg['wang_dir']), 0)
        return not occupied or allowed

    def follow_positions(self, p, count, existing=None, actual=False):
        """Evaluate both unresolved root-adjacent and chain-extension semantics."""
        root = p
        result, existing = [], set(self.stones if existing is None else existing) | {p}
        for _ in range(count):
            choices = []
            for i, (dx, dy) in enumerate(NEIGHBORS):
                q = p[0]+dx, p[1]+dy
                if self.can_stone(q, existing, True):
                    occupied = any(e.alive and (math.floor(e.pos[0]+0.5), math.floor(e.pos[1]+0.5))==q for e in self.enemies)
                    typ = {'NONE': 0, 'MELEE': 1, 'RANGED': 2}[tile(q)['buildableType']]
                    choices.append(((not occupied, typ, i), q))
            if not choices:
                break
            if actual and count>1 and self.cfg.get('random_follow', False):
                q = self.rng.choice(choices)[1]
            else:
                q = min(choices)[1]
            result.append(q)
            existing.add(q)
            p = q if self.cfg.get('follow_topology','root')=='chain' else root
        return result

    def place_stone(self, p):
        if not self.can_stone(p) or self.stock < 1 or self.dp < 2-1e-7 or self.t+1e-8 < self.stone_at:
            return False
        if sum(s['manual'] for s in self.stones.values()) >= 7:
            return False
        self.stock -= 1
        self.dp -= 2
        self.stone_at = self.t+2
        self.stones[p] = dict(manual=True, active=False, stack=0, ready=self.t+self.cfg.get('stone_build_delay',4/30),triggered=False)
        in_skill = self.wactive and in_range(p, range_cells(self.units['wang']['pos'],'4-12',self.cfg['wang_dir']), 0)
        count = min(3, self.ammo) if in_skill else 1
        count = min(count, 10-sum(not s['manual'] for s in self.stones.values()))
        follows = self.follow_positions(p, count, actual=True)
        if in_skill:
            self.ammo -= len(follows)
        for i, q in enumerate(follows):
            self.delay(0.25*(i+1), 'follow', q)
        self.action('stone', position=p, follow=follows, stock=self.stock, ammo=self.ammo, dp=round(self.dp,3))
        if self.wactive and (self.stock==0 or self.ammo==0):
            self.stop_wang()
        return True

    def start_wang(self):
        u = self.units.get('wang')
        if not u or self.wactive or u['sp'] < 50-1e-7:
            return False
        u['sp'], self.wactive, self.ammo = 0, True, 20
        overflow = self.stock
        self.stock = 8
        # Automatic excess follows need native global tie semantics. Do not fake them.
        if overflow:
            self.coverage = dict(reason='unresolved_wang_overflow_selection', t=self.t, excess=overflow)
            return False
        self.action('wang_s3')
        return True

    def stop_wang(self):
        if self.wactive:
            self.stock = min(8, self.stock+self.ammo)
            self.ammo, self.wactive = 0, False
            self.action('wang_stop', stock=self.stock)

    def update_stones(self):
        for p, s in self.stones.items():
            if s['ready']>self.t:
                continue
            lengths = []
            for dx, dy in [(1,0),(0,1)]:
                length = 1
                for sign in (-1,1):
                    i = 1
                    while (p[0]+sign*dx*i,p[1]+sign*dy*i) in self.stones and self.stones[(p[0]+sign*dx*i,p[1]+sign*dy*i)]['ready']<=self.t:
                        length += 1
                        i += 1
                lengths.append(length)
            if max(lengths)>1:
                s['active'], s['stack'] = True, max(s['stack'], min(3,max(lengths)))
        triggered=[]
        for p,s in self.stones.items():
            if s['active'] and s['ready']<=self.t and not s['triggered']:
                targets=[e for e in self.enemies if e.alive and in_range(e.pos,range_cells(p,'x-1'),self.radius)]
                if targets:
                    triggered.append((p,s,targets))
        for p,s,targets in triggered:
            s['triggered']=True
            self.delay(self.cfg.get('stone_explode_delay',1.0),'explode',p)
            self.log('stone_armed',position=p,stack=s['stack'],targets=[e.uid for e in targets])

    def process_pending(self):
        while self.pending and self.pending[0][0] <= self.t+1e-8:
            _,_,kind,data = heapq.heappop(self.pending)
            if kind=='follow':
                if data not in self.stones:
                    self.stones[data]=dict(manual=False,active=False,stack=0,ready=self.t+self.cfg.get('stone_build_delay',4/30),triggered=False)
            elif kind=='explode':
                s=self.stones.pop(data,None)
                if s:
                    targets=[e for e in self.enemies if e.alive and in_range(e.pos,range_cells(data,'x-1'),self.radius)]
                    for e in targets:self.damage(e,756*3.8*(1+.15*s['stack']),'magical','stone:'+str(data),13*s['stack'])
                    self.log('stone_trigger',position=data,stack=s['stack'],targets=[e.uid for e in targets])
            elif kind=='hit':
                uid,atk,typ,source=data
                e=next(e for e in self.enemies if e.uid==uid)
                self.damage(e,atk,typ,source)

    def policy(self):
        if self.replay is not None:
            while self.replay_index<len(self.replay) and self.replay[self.replay_index]['t']<=self.t+1e-7:
                a=self.replay[self.replay_index];self.replay_index+=1
                kind=a['action']
                if kind=='deploy': ok=self.deploy(a['operator'])
                elif kind=='stone':ok=self.place_stone(tuple(a['position']))
                elif kind=='makoto_s3':
                    ok='makoto' in self.units and self.units['makoto']['mode']=='normal' and self.units['makoto']['sp']>=15-1e-6
                    if ok:self.transform('thanatos',True)
                elif kind=='makoto_heal':
                    ok='makoto' in self.units and self.units['makoto']['mode']=='thanatos'
                    if ok:self.transform('orpheus',True)
                elif kind=='wang_s3':ok=self.start_wang()
                elif kind=='wang_stop':self.stop_wang();ok=True
                else:raise ValueError(kind)
                if not ok:self.failure=dict(reason='illegal_replay_action',t=self.t,action=a)
            return
        for name in self.cfg['order']:
            if name not in self.units:
                if self.t>=self.cfg.get(name+'_deploy',0):self.deploy(name)
                break
        m=self.units.get('makoto')
        if m and m['mode']=='normal' and m['sp']>=15-1e-8:
            targets=[e for e in self.enemies if e.alive and in_range(e.pos,range_cells(m['pos'],'x-1'),self.radius)]
            if targets and self.t>=self.cfg.get('first_skill',0):self.transform('thanatos',True)
        if 'wang' not in self.units or len(self.units)<2:return
        # Reserve no inventory at skill start; this avoids unresolved excess-placement rules.
        if self.stock==0 and self.units['wang']['sp']>=50-1e-8 and not self.wactive:self.start_wang()
        if self.t+1e-8<self.stone_at or self.stock==0 or self.dp<2:return
        alive=[e for e in self.enemies if e.alive]
        if not alive:return
        best=None
        for y in range(1,8):
            for x in range(12):
                p=(x,y)
                if not self.can_stone(p):continue
                skill=self.wactive and in_range(p,range_cells(self.units['wang']['pos'],'4-12',self.cfg['wang_dir']),0)
                follows=self.follow_positions(p, min(self.ammo,3) if skill else 1)
                if not follows:continue
                points=[p]+follows
                score=0
                for e in alive:
                    n=sum(in_range(e.pos,range_cells(q,'x-1'),self.radius) for q in points)
                    if not n:continue
                    # Short-horizon damage estimate; simulation computes actual links and delays.
                    dmg=min(e.hp,n*2091.3984)
                    urgency=1+self.cfg.get('urgency',2)/(1+e.remaining())
                    if m and m['mode']=='thanatos' and in_range(e.pos,range_cells(m['pos'],'x-1'),self.radius):
                        dmg*=self.cfg.get('m_discount',0.15)
                    score+=dmg*urgency
                if best is None or score>best[0]:best=(score,p)
        if best and best[0]>=self.cfg.get('stone_threshold',3500):self.place_stone(best[1])

    def tick_units(self):
        for name,u in list(self.units.items()):
            if name=='makoto' and u['mode']!='normal' and self.t>=u['until']:
                for e in self.enemies:
                    if e.alive and in_range(e.pos,range_cells(u['pos'],'x-1'),self.radius):self.damage(e,893*4.5,'true','allout')
                u.update(mode='normal',hp=3309,sp=0,attack_at=self.t+self.cfg.get('return_delay',1))
                self.log('return_normal')
            if (name=='wang' and not self.wactive) or (name=='makoto' and u['mode']=='normal'):
                u['sp']=min(50 if name=='wang' else 15,u['sp']+self.dt)
            if name=='makoto' and u['mode']=='orpheus':
                if self.t>=u['heal_at']:
                    for other,v in self.units.items():
                        if in_range(v['pos'],range_cells(u['pos'],'x-1'),0):v['hp']=min(3309*1.68 if other=='makoto' else 1630,v['hp']+1786*.35)
                    u['heal_at']+=1
                continue
            if name=='wang' and self.wactive:continue
            rid='3-3' if name=='wang' else ('1-1' if u['mode']=='normal' else 'x-1')
            cells=range_cells(u['pos'],rid,self.cfg[name+'_dir'])
            targets=sorted((e for e in self.enemies if e.alive and in_range(e.pos,cells,self.radius)),key=lambda e:(not e.blocked if name=='makoto' else True,e.remaining(),e.uid))
            if not targets or self.t+1e-8<u['attack_at']:continue
            if name=='wang':atk,typ,interval,count=756,'physical',.85,1
            elif u['mode']=='normal':atk,typ,interval,count=893,'physical',1.2,1
            else:atk,typ,interval,count=1786*2.3,'weak',1.0,4
            for e in targets[:count]:
                flight=dist(u['pos'],e.pos)/8 if name=='wang' else 0
                self.delay(self.first_hit*interval+flight,'hit',(e.uid,atk,typ,name))
            u['attack_at']=self.t+interval

    def tick_enemies(self):
        m=self.units.get('makoto')
        blockers=2 if m and m['mode'] in ('normal','orpheus') else 0
        blocking=sorted((e for e in self.enemies if e.alive and m and dist(e.pos,m['pos'])<=.5),key=lambda e:(not e.blocked,e.uid))[:blockers]
        for e in self.enemies:
            if not e.alive:continue
            e.blocked=e in blocking
            target=None
            if e.blocked:target='makoto'
            elif e.kind in ('dubow','dumage'):
                candidates=[n for n,u in self.units.items() if dist(e.pos,u['pos'])<=e.stats['rangeRadius']+.25]
                if candidates:target=max(candidates,key=lambda n:self.units[n]['deployed'])
            if target:
                if self.t>=e.attack_at:
                    defense=ROSTER[target]['stats']['def']
                    damage=e.stats['atk'] if e.kind=='dumage' else max(e.stats['atk']*.05,e.stats['atk']-defense)
                    # Pessimistic branch: none of Orpheus's random dodges succeed.
                    self.hurt_unit(target,damage,e.uid)
                    e.attack_at=self.t+e.stats['baseAttackTime']
                continue
            if self.t<e.wait_until:continue
            path=PATHS[e.route]
            speed=e.stats['moveSpeed']*LEVEL['options']['moveMultiplier']*(.2 if self.t<e.slow_until else 1)
            budget=speed*self.dt
            while budget>1e-9 and e.cursor<len(path):
                dest,wait=path[e.cursor]
                length=dist(e.pos,dest)
                if length<=budget+1e-9:
                    e.pos=dest;e.cursor+=1;budget-=length
                    if wait:e.wait_until=self.t+wait;break
                else:
                    e.pos=(e.pos[0]+(dest[0]-e.pos[0])*budget/length,e.pos[1]+(dest[1]-e.pos[1])*budget/length);break
            if e.cursor>=len(path):
                e.alive=False;self.leak+=1
                self.log('leak',target=e.uid,hp=e.hp,key=e.key)
                self.failure=dict(reason='leak',t=self.t,target=e.uid,key=e.key,hp=e.hp)

    def run(self, until=132.3):
        for step in range(round(until/self.dt)+1):
            self.t=round(step*self.dt,8)
            if step:self.dp=min(99,self.dp+self.dt)
            while self.spawn_index<len(SCHEDULE):
                a=SCHEDULE[self.spawn_index]
                if a['wave']!=0 or a['t']>self.t+1e-8:break
                if a['key'].split('_')[2] not in COVERED:
                    self.coverage=dict(reason='unsupported_enemy',t=self.t,key=a['key']);break
                e=Enemy(self.spawn_index,a['key'],a['route'],PATHS[a['route']][0][0],ENEMIES[a['key']]['attributes']['maxHp'])
                self.enemies.append(e);self.spawn_index+=1
                self.log('spawn',target=e.uid,key=e.key,route=e.route,position=e.pos)
            if self.coverage:break
            self.process_pending()
            self.policy()
            if self.failure or self.coverage:break
            self.update_stones()
            self.tick_units()
            self.tick_enemies()
            if self.failure:break
        return dict(validation_layer='exploratory', reproducible_in_game=False,
                    model_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    t=round(self.t,4),kills=self.kill,spawned=self.spawn_index,leaks=self.leak,
                    alive=sum(e.alive for e in self.enemies),failure=self.failure,coverage_stop=self.coverage,
                    status='opening_horizon_reached' if not self.failure and not self.coverage else 'failed_or_coverage_stop',
                    complete_clear=False,actions=self.actions,config=self.cfg,
                    assumptions=dict(dt=self.dt,enemy_hit_radius=self.radius,first_hit_interval_fraction=self.first_hit,
                                     dodge='all misses fail',routing='8-way A* without corner cutting',
                                     stone_build_delay=self.cfg.get('stone_build_delay',4/30),
                                     stone_explode_delay=self.cfg.get('stone_explode_delay',1),
                                     follow_topology=self.cfg.get('follow_topology','root'),
                                     random_follow=self.cfg.get('random_follow',False),
                                     rng='Python Random; not game RNG',rng_seed=self.cfg.get('rng_seed',0),
                                     event_order='spawn,pending,policy,stones,units,enemies; unverified',
                                     switch_delay=self.cfg.get('switch_delay',1),return_delay=self.cfg.get('return_delay',1)))


def self_check():
    assert sum(a['wave']==0 for a in SCHEDULE)==112
    assert len(SCHEDULE)==121
    assert abs(next(a['t'] for a in SCHEDULE if 'mandra' in a['key'])-230.3)<1e-5
    for a in SCHEDULE:
        p=PATHS[a['route']]
        assert tile(p[0][0])['tileKey']=='tile_start'
        assert tile(p[-1][0])['tileKey']=='tile_end'
        assert all(walkable(q) for q,_ in p)
    assert len(range_cells((0,0),'x-1'))==13
    assert in_range((2.59,0),range_cells((0,0),'x-1'),.1)
    assert not in_range((2.61,0),range_cells((0,0),'x-1'),.1)
    assert abs(756*3.8*1.3*.56-2091.3984)<1e-7
    print('PASS: 121 spawns, 112 first-wave spawns, route endpoints/passability, ranges, damage calculation')


def search(count=100, seed=1711, *, exploratory=False):
    if not exploratory:
        raise RuntimeError('Search requires explicit exploratory=True; no game-faithful model is available yet.')
    rng=random.Random(seed)
    ranged=[(x,y) for y in range(1,8) for x in range(12) if tile((x,y))['buildableType']=='RANGED' and not near_pillar((x,y)) and (x,y) not in PILLARS]
    ground=[(x,y) for y in range(1,8) for x in range(12) if tile((x,y))['buildableType']=='MELEE' and not near_pillar((x,y)) and (x,y) not in PILLARS]
    # Rank positions by independent route exposure, then search the timing/resource policy.
    path0=[p for p,_ in PATHS[0]]
    paths_bottom=[p for ri in (7,8,16,17) for p,_ in PATHS[ri]]
    wp=sorted(((sum(in_range(p,range_cells(w,'3-3',d),.1) for p in path0),w,d) for w in ranged for d in range(4)),reverse=True)[:20]
    mp=sorted(((sum(in_range(p,range_cells(m,'x-1'),.1) for p in paths_bottom),m) for m in ground),reverse=True)[:12]
    results=[]
    for i in range(count):
        if results and i%3:
            cfg=copy.deepcopy(rng.choice(sorted(results,key=lambda r:(r['t'],r['kills']),reverse=True)[:10])['config'])
        else:
            _,w,wd=rng.choice(wp);_,m=rng.choice(mp)
            cfg=dict(wang=w,wang_dir=wd,makoto=m,makoto_dir=0,order=['wang','makoto'])
        if i%7==0:_,cfg['wang'],cfg['wang_dir']=rng.choice(wp)
        if i%7==1:_,cfg['makoto']=rng.choice(mp)
        cfg.update(stone_threshold=rng.choice([1800,2600,3500,4500,6000]),m_discount=rng.choice([0,.1,.3,.6]),urgency=rng.choice([1,3,8]),first_skill=rng.choice([0,30,35,40,45,50]),makoto_dir=rng.randrange(4))
        sim=Simulation(cfg, exploratory=exploratory)
        result=sim.run()
        results.append(result)
        if i%20==0 or i==count-1:
            best=max(results,key=lambda r:(r['t'],r['kills']))
            print(json.dumps(dict(iteration=i+1,best_t=best['t'],best_kills=best['kills'],failure=best['failure']),ensure_ascii=False),flush=True)
    results.sort(key=lambda r:(r['t'],r['kills']),reverse=True)
    save('search-results.json',dict(seed=seed,runs=count,scope='fixed deployments; no pillar interactions; opening through t=132.3; heuristic stone policy',results=results))
    best=results[0]
    sim=Simulation(best['config'],record=True, exploratory=exploratory)
    result=sim.run()
    save('candidate.json',result)
    (HERE/'events.jsonl').write_text(''.join(json.dumps(e,ensure_ascii=False)+'\n' for e in sim.events),encoding='utf-8')
    save('schedule.json',dict(events=SCHEDULE,fragments=FRAGMENTS,wave_1_origin='dynamic, not an absolute timestamp'))
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--search',type=int,default=0)
    parser.add_argument('--seed',type=int,default=1711)
    parser.add_argument('--exploratory',action='store_true',help='Explicitly accept an approximate hypothesis model, not game reproduction')
    args=parser.parse_args()
    if args.search and not args.exploratory:
        parser.error('Strict search unavailable; critical mechanisms are unverified. --exploratory is required for hypothesis experiments.')
    self_check()
    if args.search:search(args.search,args.seed,exploratory=args.exploratory)
