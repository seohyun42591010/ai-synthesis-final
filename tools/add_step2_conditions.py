from pathlib import Path
p=Path('synthesis_pipeline/route_figures.py');s=p.read_text('utf-8')
s+='''

def conditions_yield(context,destination):
    """Compact summary of saved condition candidates and yield applicability."""
    cond=context['model_outputs']['conditions'];ask=[x for x in cond if x['source_model']=='askcos'];par=[x for x in cond if x['source_model']=='parrot']
    if len(ask)!=3 or len(par)!=3:raise ValueError('expected six saved candidates')
    if any(x['status']!='not_applicable' or x['reportable_yield_percent'] is not None for x in context['yield_assessments']):
        raise ValueError('yield state inconsistent')
    im=Image.new('RGB',(2800,1170),'white');d=ImageDraw.Draw(im);ink='#17324D';teal='#087E78';gray='#596A78'
    d.text((85,35),'az-1 · 조건 예측과 수율 적용성',font=_font(57,True),fill=ink)
    d.text((85,125),'선택 구조: 2,4-디메틸벤젠티올 + 2-(피페라진-1-일)아닐린 → 보티옥세틴 유리염기',font=_font(38),fill=ink)
    for i,(title,rows) in enumerate([('ASKCOS · 반응 온도 제공',ask),('Parrot · 온도/시간 미제공',par)]):
        x=85+i*1370;d.rounded_rectangle((x,240,x+1295,825),radius=25,outline=teal,width=5)
        d.text((x+35,275),title,font=_font(43,True),fill=teal)
        for j,row in enumerate(rows):
            y=370+j*130
            if i==0:
                extra=', '.join(NAMES.get(a['smi_or_name'],a['smi_or_name']) for a in row['raw_agents'] if a['smi_or_name'] not in NAMES or a['smi_or_name'] not in ('Cc1ccc(S)c(C)c1','Nc1ccccc1N1CCNCC1'))
                line=f"{row['rank']}위  {row['temperature_kelvin']:.2f} K / {row['temperature_celsius']:.2f} °C   score {row['source_score']:.5f}"
                d.text((x+35,y),line,font=_font(33),fill=ink);d.text((x+35,y+48),extra,font=_font(29),fill=gray)
            else:
                slots=row['raw_agents'];line=f"{row['rank']}위  score {row['source_score']:.4f}"
                detail='  '.join(f'{k}: {slots[k] or "빈 슬롯"}' for k in ('solvent1','solvent2','reagent1'))
                d.text((x+35,y),line,font=_font(33),fill=ink);d.text((x+35,y+48),detail,font=_font(29),fill=gray)
    d.text((85,895),'Yield-BERT / DRFP: 적용 불가 · AI 예측 수율 미제시',font=_font(43,True),fill='#B64040')
    d.text((85,970),'문헌 수율 9건: 다른 반응의 비교 자료이며 az-1의 AI 예측 수율이 아님',font=_font(36),fill=ink)
    d.text((85,1070),'점수는 모델별 순위 지표. 원본 amt·성분·슬롯·시간 미제공 상태는 본문 조건표에 보존.',font=_font(29),fill=gray)
    path=Path(destination);path.parent.mkdir(parents=True,exist_ok=True);im.save(path,dpi=(300,300));return im.size
'''
p.write_text(s,'utf-8')
p=Path('tools/generate_step2.py');s=p.read_text('utf-8').replace('route_comparison,bond_changes,NAMES','route_comparison,bond_changes,conditions_yield,NAMES').replace("print(bond_changes(c,out/'bond_changes.png'))","print(bond_changes(c,out/'bond_changes.png'))\nprint(conditions_yield(c,out/'conditions_yield.png'))");p.write_text(s,'utf-8')
