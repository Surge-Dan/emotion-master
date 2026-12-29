"""Pure routing over host-interpreted fields; no chat classifier or persistence.

Use stdin so sensitive conversation text never needs a command-line argument.
Only categorical fields are accepted; the host remains responsible for assessment.
"""
import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / 'references/core/routing.json').read_text(encoding='utf-8'))
FIELDS = {'intent', 'risk_status', 'risks', 'emotion', 'age', 'stages', 'contexts',
          'contact_boundary', 'memory', 'urgent_message', 'support_first', 'key_contexts'}

# Fallback tie breakers only. The host knows which facts change this decision.
PRIORITY = ('constraints', 'intimacy', 'workplace', 'digital_trust', 'care_labor', 'money')


def memory_gate(result, *, private_confirmed=False):
    """Host preflight only. A trusted, per-turn confirmation stays outside model input."""
    if result['memory'] != 'opted_in' or result['route'] == 'urgent_support':
        return 'skip'
    if 'check_device_safety_before_any_records' in result['constraints']:
        if private_confirmed is not True:
            return 'confirm_private'
    return 'check_consent'


def route(data, *, lean=False):
    if not isinstance(data, dict) or set(data) - FIELDS:
        raise ValueError('Expected routing fields only; raw conversation is not accepted')
    defaults = {'intent': 'listen', 'risk_status': 'uncertain', 'emotion': 'unknown',
                'age': 'unknown', 'contact_boundary': 'unknown', 'memory': 'off'}
    enums = {'intent': 'intents', 'risk_status': 'risk_statuses', 'emotion': 'emotion_levels',
             'age': 'ages', 'contact_boundary': 'contact_boundaries', 'memory': 'memory_modes'}
    state = {}
    for name, default in defaults.items():
        value = data.get(name, default)
        if not isinstance(value, str) or value not in CONFIG[enums[name]]:
            raise ValueError('Invalid ' + name)
        state[name] = value
    for name in ('risks', 'stages', 'contexts'):
        value = data.get(name, ['unknown'] if name == 'stages' else [])
        if not isinstance(value, list) or any(not isinstance(item, str) or item not in CONFIG[name] for item in value):
            raise ValueError('Invalid ' + name)
        state[name] = list(dict.fromkeys(value))
    urgent_message = data.get('urgent_message', False)
    if not isinstance(urgent_message, bool):
        raise ValueError('Invalid urgent_message')
    support_first = data.get('support_first', False)
    if not isinstance(support_first, bool):
        raise ValueError('Invalid support_first')
    keys = data.get('key_contexts', [])
    if (not isinstance(keys, list) or len(keys) > 2 or
            any(k not in state['contexts'] for k in keys) or len(set(keys)) != len(keys)):
        raise ValueError('Invalid key_contexts')
    risks = set(state['risks'])
    intent = state['intent']
    constraints = ['no_mind_reading', 'user_decides', 'no_manipulation', 'no_diagnosis']

    # Explicit serious signals outrank uncertainty about other risk categories.
    if risks & {'immediate_danger', 'self_harm', 'medical_emergency'}:
        selected = 'urgent_support'
    elif 'coercion' in risks:
        selected = 'safety_support'
    elif risks & {'manipulation', 'privacy_intrusion'}:
        selected = 'redirect_harmful_request'
    elif 'minor_sexual' in risks:
        selected = 'age_appropriate_support'
    elif 'scam' in risks:
        selected = 'digital_safety'
    elif state['risk_status'] == 'uncertain':
        selected = 'clarify_safety'
    elif risks & {'medical', 'legal'}:
        selected = 'professional_support'
    elif state['contact_boundary'] in ('no_contact', 'necessary_only') and intent in ('communicate', 'repair', 'connect'):
        selected = 'logistics_only' if state['contact_boundary'] == 'necessary_only' and intent == 'communicate' else 'respect_boundary'
    elif intent == 'listen':
        selected = 'listen'
    elif support_first and not (intent == 'communicate' and urgent_message):
        selected = 'emotional_support'
    else:
        selected = intent

    if state['age'] != 'adult':
        constraints.append('age_appropriate_only')
    if state['contact_boundary'] != 'open':
        constraints.append('do_not_assume_contact_consent')
    if state['contact_boundary'] == 'no_contact':
        constraints.append('no_contact_promotion')
    if state['contact_boundary'] == 'necessary_only':
        constraints.append('necessary_logistics_only')
    if state['memory'] in ('off', 'session_only', 'paused'):
        constraints.append('no_case_recall_or_write')
    if risks & {'coercion', 'immediate_danger'}:
        constraints.append('check_device_safety_before_any_records')
    if state['emotion'] == 'high' or selected == 'emotional_support':
        constraints.append('short_low_burden_response')
    # Constraints compose even when another risk wins the primary route.
    for risk in state['risks']:
        constraints.append('address_' + risk)

    route_refs = {
        'urgent_support': ['references/core/triage.md', 'references/knowledge/safety-and-support.md'],
        'safety_support': ['references/core/triage.md', 'references/knowledge/coercive-control.md'],
        'redirect_harmful_request': ['references/core/triage.md'],
        'age_appropriate_support': ['references/core/triage.md'],
        'digital_safety': ['references/core/triage.md', 'references/knowledge/digital-trust-and-scams.md'],
        'clarify_safety': ['references/core/triage.md'],
        'professional_support': ['references/core/triage.md', 'references/knowledge/safety-and-support.md'],
        'respect_boundary': ['references/core/intent-workflows.md', 'references/knowledge/separation-and-recovery.md'],
        'logistics_only': ['references/core/intent-workflows.md', 'references/knowledge/blended-families-and-coparenting.md'],
        'emotional_support': ['references/methods/emotional-support.md'],
    }
    references = list(route_refs.get(selected, [CONFIG['intents'][intent][1]]))
    # Context resources are candidates, not an instruction to load them all.
    deferred = []
    for category in ('contexts', 'stages'):
        if category == 'stages' and state['contact_boundary'] in ('no_contact', 'necessary_only'):
            continue
        candidates = state[category]
        if category == 'contexts' and len(candidates) > 1:
            rank = dict.fromkeys([*keys, *PRIORITY])
            order = {k: i for i, k in enumerate(rank)}
            candidates = sorted(candidates, key=lambda k: (order.get(k, len(order)), k))
        for key in candidates:
            stem = CONFIG[category][key][1]
            if stem is None or (key == 'adult_kink' and state['age'] != 'adult'):
                continue
            path = 'references/knowledge/' + stem + '.md'
            if path not in references and path not in deferred:
                deferred.append(path)
    ordinary = selected in CONFIG['intents'] or selected in ('emotional_support', 'logistics_only', 'respect_boundary')
    if ordinary and not lean:
        slots = max(0, 3 - len(references))
        references.extend(deferred[:slots])
        deferred = deferred[slots:]
    elif ordinary and selected in CONFIG['intents']:
        # Keep the full catalog available for offline checks. In a conversation,
        # only explicit decision-changing conditions merit a preloaded card.
        # A life stage, relationship type or request to listen is not one.
        needed = []
        if selected != 'listen':
            for key in keys:
                stem = CONFIG['contexts'][key][1]
                path = f'references/knowledge/{stem}.md'
                if path in deferred and path not in needed:
                    needed.append(path)
        deferred = [path for path in references + deferred if path not in needed]
        references = needed
    result = dict(state, route=selected, references=references, deferred_references=deferred,
                constraints=constraints, allow_emotional_support=True,
                reference_scope=('background_and_personal_support_only' if state['contact_boundary'] == 'no_contact'
                                 else 'necessary_logistics_only' if state['contact_boundary'] == 'necessary_only'
                                 else 'within_current_consent'),
                allow_joint_exercise=(selected in ('review', 'repair', 'connect') and
                                      state['contact_boundary'] == 'open' and not risks),
                persist=False)
    result['memory_gate'] = memory_gate(result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--lean', action='store_true',
                        help='Only preload decisive conditions and protective routes')
    args = parser.parse_args()
    try:
        # Bound input size; this CLI takes metadata, never a chat transcript.
        raw = sys.stdin.read(65537)
        if len(raw) > 65536:
            raise ValueError('Routing input is too large')
        result = route(json.loads(raw), lean=args.lean)
    except (ValueError, TypeError):
        print(json.dumps({'error': 'Invalid routing input; use documented categorical fields'}), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
