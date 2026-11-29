"""Check token-card timing and queue interaction without claiming a full battle."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from arkengine.cards import TokenCard, TokenCardRules
from arkengine.frames import FrameLoop, Phase
from arkengine.wang import WangStoneQueues, BuildResult

RUN = ROOT/'runs/2026-11-17-H9-6-independent'


def main():
    request = json.loads((RUN/'request.json').read_text('utf-8'))
    stone = json.loads((RUN/'input/stone.json').read_text('utf-8'))
    base = stone['phases'][2]['attributesKeyFrames'][-1]['data']
    additions = {x['key']: x['value'] for x in request['roster']['wang']['module_data']
                 ['tokenAttributeBlackboard']['token_10064_wang_stone1']}
    cooldown = int(base['respawnTime']*30)
    cost = int(base['cost'] + additions['cost'])
    assert (cooldown, cost) == (60, 2)
    # Limits are test inputs. Resolving potential/talent/card-buff limit changes
    # is a separate unfinished attribute pipeline, not silently assumed here.
    rules = TokenCardRules(cost, cooldown, stack_limit=8, deployed_limit=7)
    checks = {}
    loop = FrameLoop()
    card = TokenCard(rules, stock=7, host_alive=True)
    wallet = [10]
    spawns = []

    def deploy(unit_id, allowed=True, success=True):
        wallet[0] = card.manual_deploy(loop, unit_id=unit_id, available_cost=wallet[0],
                                      check_placement=lambda: allowed,
                                      spawn=lambda: spawns.append((loop.frame, unit_id)) is None and success)

    def inputs(loop):
        if loop.frame == 1:
            deploy('first')
            deploy('same_frame')
        elif loop.frame == 10:
            before = card.remaining_frames
            card.recycle(loop, 'first')
            assert card.remaining_frames == before
            assert card.stock == 6
        elif loop.frame == 20:
            before = card.remaining_frames
            assert card.recharge(loop, 8) == 6
            assert card.remaining_frames == before
        elif loop.frame == 60:
            deploy('one_frame_early')
        elif loop.frame == 61:
            deploy('second')

    loop.register(Phase.DECK, card.tick)
    loop.register(Phase.INPUT, inputs)
    loop.advance(30)
    before = (loop.frame, card.remaining_frames)
    loop.paused = True
    loop.advance(100)
    assert before == (loop.frame, card.remaining_frames)
    loop.paused = False
    loop.advance(31)
    assert spawns == [(1, 'first'), (61, 'second')]
    assert wallet[0] == 6 and card.stock == 7 and card.remaining_frames == 60
    checks['60_frame_shared_cooldown_and_exact_ready_boundary'] = True
    checks['same_frame_and_frame_59_rejected_before_world_spawn'] = True
    checks['recycle_and_recharge_do_not_reset_cooldown'] = True
    checks['pause_does_not_advance_card_timer'] = True

    # Test the components on the same clock, with an explicit synthetic ability
    # scheduling event. This does NOT assume manual deploy and real Born coincide.
    coupled = FrameLoop()
    coupled_card = TokenCard(rules, stock=2, host_alive=True)
    attempts = []
    queues = WangStoneQueues(build_delay=4, token_explode_delay=30, projectile_explode_delay=30,
                             build=lambda m, r, f: attempts.append(f) or BuildResult.SUCCESS,
                             cancel_build=lambda *a: None, explode=lambda *a: True,
                             clear_invalid_stone=lambda *a: None)
    queues.register_map('fixture')

    def coupled_inputs(loop):
        if loop.frame == 1:
            assert coupled_card.manual_deploy(loop, unit_id='token', available_cost=2,
                                              check_placement=lambda: True, spawn=lambda: True) == 0
            queues.add_build('fixture', key='synthetic_follow_event', center=(0, 0), frame=1, extra_count=3)
        if loop.frame == 10:
            # Explicit trigger event, distinct from deployment. Explosion is
            # queued for frame 40, not unconditionally for frame 31.
            queues.add_explosion('fixture', key='synthetic_trigger_event', position=(0, 0),
                                 frame=10, source_kind='token')

    coupled.register(Phase.DECK, coupled_card.tick)
    coupled.register(Phase.INPUT, coupled_inputs)
    coupled.register(Phase.ENVIRONMENT, queues.tick)
    coupled.advance(40)
    assert attempts == [5, 9, 13, 17]
    assert coupled_card.stock == 1 and coupled_card.remaining_frames == 21
    assert [x['frame'] for x in coupled.events if x['kind']=='wang_explode_attempt'] == [40]
    checks['separate_card_cooldown_follow_queue_and_trigger_delay'] = True

    for case, kwargs in [('cost', {'available_cost': 1}), ('tile', {'allowed': False}),
                         ('spawn', {'success': False}), ('stock', {'stock': 0}),
                         ('host', {'host_alive': False}), ('limit', {'deployed_limit': 0})]:
        trial = FrameLoop()
        trial_rules = TokenCardRules(cost, cooldown, 8, kwargs.get('deployed_limit', 7))
        c = TokenCard(trial_rules, stock=kwargs.get('stock', 1), host_alive=kwargs.get('host_alive', True))
        initial_stock = c.stock
        money = kwargs.get('available_cost', 2)

        def action(loop):
            result = c.manual_deploy(loop, unit_id='rejected', available_cost=money,
                                    check_placement=lambda: kwargs.get('allowed', True),
                                    spawn=lambda: kwargs.get('success', True))
            assert result == money and c.stock == initial_stock and c.remaining_frames == 0 and not c.active

        trial.register(Phase.DECK, c.tick)
        trial.register(Phase.INPUT, action)
        trial.step()
    checks['rejected_deployment_does_not_consume_resources_or_start_cooldown'] = True
    output = {'verification_layer': 'component integration with explicit synthetic world callbacks',
              'game_runtime_validated': False, 'complete_battle_simulated': False,
              'resolved_from_snapshot': {'cost': cost, 'cooldown_frames': cooldown},
              'test_only_limit_inputs': {'stack_limit': 8, 'deployed_limit': 7}, 'checks': checks,
              'source_hashes': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in [ROOT/'arkengine/cards.py', Path(__file__)]}}
    (RUN/'token-card-validation.json').write_text(json.dumps(output, ensure_ascii=False, indent=2), 'utf-8')
    (RUN/'token-card-traces.json').write_text(json.dumps({'cooldown': loop.events, 'coupled': coupled.events},
                                                       ensure_ascii=False, indent=2), 'utf-8')
    print(json.dumps(output, ensure_ascii=False))


if __name__ == '__main__':
    main()
