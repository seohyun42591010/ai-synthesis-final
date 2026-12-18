"""Deterministic structure depictions for the one verified forward step."""
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from rdkit import Chem
from rdkit.Chem import rdDepictor
from rdkit.Chem.Draw import rdMolDraw2D

from .input_validation import canonical


def molecule_png(smiles, width, height):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        raise ValueError("그림 입력 구조 오류")
    rdDepictor.Compute2DCoords(mol)
    drawer = rdMolDraw2D.MolDraw2DCairo(width, height)
    options = drawer.drawOptions()
    options.padding = 0.08
    options.bondLineWidth = 6
    options.maxFontSize = 84
    options.updateAtomPalette({6: (0.07, 0.15, 0.22), 7: (0.10, 0.29, 0.71),
                               16: (0.72, 0.36, 0.01)})
    drawer.DrawMolecule(mol)
    drawer.FinishDrawing()
    png = drawer.GetDrawingText()
    check = Chem.MolFromPNGString(png)
    if check is None or canonical(Chem.MolToSmiles(check)) != canonical(smiles):
        raise ValueError("RDKit 그림 내장 분자 불일치")
    return png


def font(size, bold=False):
    for face in (("arialbd.ttf", "DejaVuSans-Bold.ttf") if bold else ("arial.ttf", "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(face, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def render(out: Path, step):
    folder = out / "figures"
    folder.mkdir()
    entries = []
    images = []
    if step.reactants != ["Cc1ccc(S)c(C)c1", "Nc1ccccc1N1CCNCC1"]:
        raise ValueError("출발물질 라벨 순서 불일치")
    labels = ["2,4-Dimethylbenzenethiol", "2-(Piperazin-1-yl)aniline", "Vortioxetine"]
    names = ["thiol", "aniline", "vortioxetine"]
    for i, smi in enumerate([*step.reactants, step.product_smiles]):
        png = molecule_png(smi, [1320, 1680, 2400][i], 960)
        path = folder / (names[i] + ".png")
        path.write_bytes(png)
        image = Image.open(BytesIO(png)).convert("RGB")
        entries.append(dict(id=names[i], smiles=smi, path=path.relative_to(out).as_posix(),
                            size=list(image.size), verification="RDKit PNG molecule round-trip"))
        images.append(image)
    page = Image.new("RGB", (3500, 970), "white")
    draw = ImageDraw.Draw(page)
    ink, teal = "#102637", "#006B67"
    draw.text((90, 57), "AiZynthFinder   /   Predicted forward transformation", font=font(57, True), fill=ink)
    draw.text((3410, 92), "AZ-1    /    STEP 01", font=font(38, True), fill=teal, anchor="rm")
    draw.line((90, 160, 3410, 160), fill="#BAD4D3", width=4)
    placements = []
    for i, image in enumerate(images):
        x = (438, 1375, 2790)[i]
        image.thumbnail(((710, 870, 1260)[i], 560), Image.Resampling.LANCZOS)
        left, top = x-image.width//2, 486-image.height//2
        page.paste(image, (left, top))
        placements.append([left, top, image.width, image.height])
        draw.text((x, 831), labels[i], anchor="mm", font=font(48, True), fill=ink)
        draw.text((x, 905), ("Reactant 1", "Reactant 2", "Free base")[i],
                  anchor="mm", font=font(39), fill=teal)
    draw.text((850, 486), "+", font=font(102), anchor="mm", fill=ink)
    draw.line((1850, 486, 2095, 486), fill=teal, width=12)
    draw.polygon([(2130, 486), (2072, 455), (2072, 517)], fill=teal)
    path = folder / "forward_route.png"
    page.save(path, dpi=(300, 300))
    entries.append(dict(id="forward_route", path=path.relative_to(out).as_posix(),
                        size=list(page.size), reaction_smiles=step.reaction_smiles_forward,
                        order=names, placements=placements, verification="composed from checked PNGs"))
    return entries
