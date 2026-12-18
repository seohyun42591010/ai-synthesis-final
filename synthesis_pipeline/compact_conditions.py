"""Lossless condition presentation; values come only from verified context."""
NAMES = {
    'Cc1ccc(S)c(C)c1': '2,4-디메틸벤젠티올',
    'Nc1ccccc1N1CCNCC1': '2-(피페라진-1-일)아닐린',
    'Cc1ccccc1': '톨루엔', 'O': '물', 'CCOC(C)=O': '아세트산 에틸',
    'O=C([O][K])[O][K]': '탄산칼륨',
}
REACTANTS = tuple(NAMES)[:2]


def condition_layout(context):
    definitions = [f'R{i}: {NAMES[smi]}; 원본 SMILES {smi}; role REACTANT'
                   for i, smi in enumerate(REACTANTS, 1)]
    ask = [('후보 순위', '추가 성분 및 amt', 'R1/R2 amt', '온도(K 및 °C)', 'score')]
    par = [('후보 순위', 'solvent1', 'solvent2', 'reagent1', 'score')]
    extra = {}
    shared = {}
    candidates = context['model_outputs']['conditions']
    for c in candidates:
        if c['step_id'] != 'az-1-s1':
            raise ValueError('compact conditions require selected step az-1-s1')
        if c['time_hours'] is not None:
            raise ValueError('time supplied: update presentation contract')
        if c['source_model'] == 'askcos':
            amounts, additions = {}, []
            for a in c['raw_agents']:
                smi = a['smi_or_name']
                if smi in REACTANTS:
                    if a.get('role') != 'REACTANT' or smi in amounts:
                        raise ValueError('unexpected reactant role or duplicate')
                    amounts[smi] = str(a['amt'])
                else:
                    name = NAMES.get(smi, smi)
                    role = a.get('role', '미지정')
                    extra[smi] = (name, role)
                    additions.append(f"{name} {a['amt']}")
            ask.append((str(c['rank']), '; '.join(additions),
                        '\n'.join(f'R{i} {amounts[s]}' for i,s in enumerate(REACTANTS,1)),
                        f"{c['temperature_kelvin']} K\n{c['temperature_celsius']} °C",
                        str(c['source_score'])))
        elif c['source_model'] == 'parrot':
            a = c['raw_agents']
            for slot in ('catalyst1', 'reagent2'):
                if slot in shared and shared[slot] != a[slot]:
                    raise ValueError('non-common slot cannot be collapsed')
                shared[slot] = a[slot]
            if c['temperature_kelvin'] is not None or c['temperature_celsius'] is not None:
                raise ValueError('temperature supplied: update Parrot presentation')
            par.append((str(c['rank']), *(a[s] or '빈 슬롯' for s in ('solvent1','solvent2','reagent1')),
                        str(c['source_score'])))
        else:
            raise ValueError('unknown condition model')
    notes = [f'{name}: 원본 SMILES {smi}; role {role}.' for smi, (name, role) in extra.items()]
    notes += ['ASKCOS amt의 물리 단위 미확인. 추가 성분의 미지정 역할은 확정하지 않는다. 반응 시간 미제공.',
              '; '.join(f"Parrot {slot}: " + ('빈 슬롯' if value == '' else '종료 토큰 [EOS]' if value == '[EOS]' else value)
                        for slot, value in shared.items()) + '.',
              'Parrot 온도·시간 미제공. Cl은 원본 표기이며 물질·제형을 확정하지 않는다. 두 모델의 score 정의는 서로 다르다.']
    if len(ask) != 4 or len(par) != 4:
        raise ValueError('expected three candidates per model')
    return definitions, ask, par, notes
