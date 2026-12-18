from pathlib import Path
p=Path('synthesis_pipeline/route_figures.py');s=p.read_text('utf-8');a=s.index('        # Retrosynthesis arrows');b=s.index('    d.text((105,2020)',a)
s=s[:a]+'''        # Direction is explicit and separate from molecule bonds.
        d.text((2750,y+320),'← 표적의 역합성 분해',anchor='mm',font=_font(29,True),fill=teal)
'''+s[b:]
# Shorten the lower right line so it does not exceed the canvas.
s=s.replace("d.text((105,2020),'화살표: 표적에서 출발물질로 향하는 역합성 방향. 점수는 모델 내부 상태 점수이며 성공 확률·수율이 아니다.'", "d.text((105,2020),'← 표적에서 출발물질로 향하는 역합성 방향. 점수는 내부 상태 점수이며 수율이 아니다.'")
p.write_text(s,'utf-8')
