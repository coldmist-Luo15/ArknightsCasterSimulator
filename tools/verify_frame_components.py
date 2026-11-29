"""Exercise frame/queue interactions using declared synthetic ability outcomes."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.frames import FPS, FrameLoop, Phase
from arkengine.wang import BuildResult, WangStoneQueues

RUN = ROOT/'runs/2026-11-17-H9-6-independent'


def main():
    policy = json.loads((ROOT/'mechanics/timebase.json').read_text(encoding='utf-8'))
    assert policy['logic_frames_per_second'] == FPS == 30
    cfg = next(r['tree'] for r in json.loads((RUN/'input/stone-env.json').read_text(encoding='utf-8'))
               if '_stoneBuildDelay' in r.get('tree', {}))
    checks, traces = {}, {}

    def queues(build, cancel=lambda *args: None, explode=lambda *args: True, clear=lambda *args: None):
        q = WangStoneQueues(build_delay=cfg['_stoneBuildDelay'], token_explode_delay=cfg['_tokenStoneExplodeDelay'],
                            projectile_explode_delay=cfg['_projectileStoneExplodeDelay'], build=build,
                            cancel_build=cancel, explode=explode, clear_invalid_stone=clear)
        q.register_map('token')
        return q

    loop = FrameLoop()
    q = queues(lambda *args: BuildResult.SUCCESS)

    def command(clock):
        if clock.frame == 1:
            q.add_build('token', key='s3_sample', center=(4, 5), frame=clock.frame, extra_count=3)
            clock.emit('synthetic_input', request='s3_sample')

    loop.register(Phase.ENVIRONMENT, q.tick)
    loop.register(Phase.INPUT, command)
    loop.advance(18)
    assert [e['frame'] for e in loop.events if e['kind'] == 'wang_build_attempt'] == [5, 9, 13, 17]
    assert q.maps['token']['builds'] == []
    assert str(loop.seconds) == '3/5'
    checks['free_initial_build_plus_three_extra_attempts'] = True
    traces['s3_scheduling_only'] = loop.events

    loop = FrameLoop()
    q = queues(lambda m, r, f: BuildResult.RETRY if f in (5, 6) else BuildResult.SUCCESS)
    q.add_build('token', key='retry', center=(1, 1), frame=1, extra_count=2)
    loop.register(Phase.ENVIRONMENT, q.tick)
    loop.advance(14)
    assert [(e['frame'], e['result']) for e in loop.events] == [(5, 'retry'), (6, 'retry'), (7, 'success'), (9, 'success'), (13, 'success')]
    checks['retry_preserves_original_deadline_and_free_build'] = True
    traces['retry'] = loop.events

    loop = FrameLoop()
    q = queues(lambda *args: BuildResult.SUCCESS)
    for key in ('earlier', 'later'):
        q.add_build('token', key=key, center=(1, 1), frame=0, extra_count=0)
    loop.register(Phase.ENVIRONMENT, q.tick)
    loop.advance(4)
    assert [e['request'] for e in loop.events] == ['later', 'earlier']
    checks['equal_deadlines_process_later_insertions_first'] = True

    calls = []
    q = queues(lambda m, r, f: BuildResult.CANCEL if r.key == 'cancel' else BuildResult.OWNER_GONE,
               cancel=lambda m, r, f: calls.append(r.key))
    q.add_build('token', key='cancel', center=(1, 1), frame=0, extra_count=3)
    q.add_build('token', key='owner_gone', center=(1, 1), frame=0, extra_count=3)
    loop = FrameLoop()
    loop.register(Phase.ENVIRONMENT, q.tick)
    loop.advance(4)
    assert calls == ['cancel'] and not q.maps['token']['builds']
    checks['cancel_notifies_ability_owner_gone_only_removes_request'] = True

    order = []
    q = queues(lambda m, r, f: order.append(('build', m)) or BuildResult.SUCCESS,
               explode=lambda m, r, f: order.append(('explode', m)) or True)
    q.register_map('projectile')
    for m in q.maps:
        q.add_build(m, key=m, center=(0, 0), frame=26, extra_count=0)
        q.add_explosion(m, key=m, position=(0, 0), frame=0, source_kind=m)
    loop = FrameLoop()
    loop.register(Phase.ENVIRONMENT, q.tick)
    loop.advance(30)
    assert order == [('build', 'token'), ('build', 'projectile'), ('explode', 'token'), ('explode', 'projectile')]
    checks['all_map_builds_before_all_map_explosions'] = True

    cleared = []
    q = queues(lambda *args: BuildResult.SUCCESS, explode=lambda *args: False,
               clear=lambda m, r, f: cleared.append((r.position, f)))
    q.add_explosion('token', key='gone', position=(2, 4), frame=0, source_kind='token')
    loop = FrameLoop()
    loop.register(Phase.ENVIRONMENT, q.tick)
    loop.advance(35)
    assert cleared == [((2, 4), 30)] and not q.maps['token']['explosions']
    checks['failed_explosion_clears_pending_position_once'] = True

    loop = FrameLoop()
    order = []
    for phase in (Phase.LATE_OBJECTS, Phase.ENVIRONMENT, Phase.INPUT, Phase.OBJECTS):
        loop.register(phase, lambda clock: order.append(clock.phase.name))
    loop.paused = True
    loop.advance(30)
    assert loop.frame == 0 and not order
    loop.paused = False
    loop.advance(1)
    assert order == ['OBJECTS', 'INPUT', 'ENVIRONMENT', 'LATE_OBJECTS']
    checks['native_phase_order_and_pause_without_logic_frame'] = True

    def fail(clock):
        raise NotImplementedError('unbound synthetic ability')

    loop = FrameLoop()
    loop.register(Phase.ENVIRONMENT, fail)
    try:
        loop.step()
    except NotImplementedError:
        pass
    else:
        raise AssertionError('Unknown ability was ignored')
    try:
        loop.step()
    except RuntimeError:
        pass
    else:
        raise AssertionError('Partially failed frame resumed')
    assert loop.events[-1]['kind'] == 'model_stop'
    checks['unknown_mechanism_stops_and_cannot_silently_resume'] = True

    q = queues(lambda *args: BuildResult.SUCCESS)
    q.add_explosion('token', key='first', position=(1, 1), frame=0, source_kind='token')
    try:
        q.add_explosion('token', key='second', position=(1, 1), frame=0, source_kind='token')
    except NotImplementedError:
        pass
    else:
        raise AssertionError('Unsupported stacked trigger map accepted')
    checks['unverified_stacked_trigger_map_rejected'] = True

    report = {'verification_layer': 'component interaction scenarios with synthetic ability outcomes',
              'game_runtime_validated': False, 'complete_battle_simulated': False, 'checks': checks,
              'source_hashes': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in [ROOT/'arkengine/frames.py', ROOT/'arkengine/wang.py', Path(__file__)]}}
    (RUN/'frame-component-validation.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    (RUN/'frame-component-traces.json').write_text(json.dumps(traces, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
