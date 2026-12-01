"""Os vectores de teste do pronuncia.js (23 Nov 2026): o que o Python dá (pronuncia-pt e tiny_voca.text com o front
end pt) para as frases dos dados e para casos difíceis. O teste (node docs/test/conferir.mjs) exige que o JavaScript
dê exactamente o mesmo, fonema a fonema.

    TINY_VOCA_FRONTEND=pt PYTHONPATH=src:pronuncia-pt-0.4 python docs/test/vectores.py [--todas] > docs/test/vectores.json

Desde 30 Nov 2026 os vectores são os do pronuncia-pt 0.4.5 (a pronúncia da 2.1; a 0.4.3 era a da 2.0); a 0.2.0 da 1.1 fica em pronuncia-pt/.
"""
import json, random, sys
from pathlib import Path
import pronuncia_pt
from tiny_voca.text import phonemize, NothingToPronounce

DIFICEIS = [
    "Bom dia. Hoje vamos ao jardim ver as roseiras e podar as macieiras, antes que chegue o Inverno.",
    "Quanto custa? São 3,50 € por quilo, às 10h30.", "Custa 1,01 € e 21,00 €.", "Chego às 9h e saio às 17h05.",
    "Em 1942 havia 1.250 sócios; em 2024, 123456789012345.", "Taxa de 7 % e 100%.", "Pi é 3,14159; meio é 0,5.",
    "A acção do director foi óptima, de facto.", "O exacto objecto da adopção.", "Já leste o livro? O vento vem de leste, a leste do rio.",
    "Ele disse: «Não!» — e foi-se embora… (sem mais).", "Dá-mo, no-lo disse.", "O ÑANDÚ e o pinguim.", "Ação, ótimo, diretor, fato.",
    "Hífen-com-hífen e ex-aluno.", "Quê? Porquê! Porque sim.", "Os ossos, as asas e os olhos.", "Seis homens e dez mulheres.",
    "Extra texto exame êxito.", "Queijo, guerra, aguenta, quando, linguiça, frequente.", "Rainha, moinho, saúde, país, juiz.",
    "Mãe, pães, põe, mão, irmãos, falam, falaram.", "Também tem bens e homens.", "Rio, rua, carro, honra, Israel.",
    "...", "!!!", "123", "Olá   mundo\n\ttabs", "“Aspas” ‘simples’ – travessão ― outro [parênteses].",
    "Café com açúcar à tarde.", "Sexta, próximo, máximo, táxi, fixo.", "Choveu muito na quinta-feira.",
    # os homógrafos de contexto (pronuncia-pt 0.3.0)
    "Tenho sede; vou à sede da junta beber água.", "A empresa tem sede social em Lisboa.", "Braga é sede de concelho.",
    "Morria de sede.", "Vamos matar a sede.", "A seca deste ano.", "A terra seca não dá nada.", "A roupa seca ao sol.",
    "O vento seca a terra depressa.", "Que seca!", "Um molho de lenha.", "O molho de tomate.", "Eu molho as plantas.",
    "Pus o bacalhau de molho.", "O cheiro de molho enche a casa.", "Dois molhos de salsa.",
    "Do lado leste do monte.", "O vento leste seca as terras.", "Leste do rio fica a vila.", "Que seca de conversa!",
    # 0.4.3 (29 Nov 2026): colher, gosto, almoço e acordo pelo contexto
    "Uma colher de sopa e duas colheres de açúcar.", "Vou colher as uvas; estão a colher os figos.", "Melhor sem colher do que sem sopa.",
    "Eu gosto de ti, mas não gosto disso.", "Tenho muito gosto em conhecê-lo; o gosto é amargo.", "É a que eu mais gosto.",
    "O almoço está pronto; eu almoço cedo.", "Chegámos a acordo. Eu acordo cedo; quando acordo, tomo café.", "Acordo cedo todos os dias.",
    # 0.4.4 (30 Nov 2026): o verbo molhar aberto, e o «de molho» só depois de pôr, deixar, ficar ou estar
    "A chuva molha tudo; não molhes os pés, eles molham o pão.", "Molho o pão no café.", "Gosto de molho picante.",
    "Comprei um frasco de molho.", "Deixa a roupa de molho em água fria.", "Estou de molho com gripe.", "O molhe do porto.", "Ainda tens aquele bacalhau de molho?", "Tenho um frasco de molho.",
    # 0.4.6 (1 Dez 2026): o «de molho» seguido de «de» continua fechado
    "Pôr o bacalhau de molho de véspera é meio caminho andado.", "Deixa o grão de molho de um dia para o outro.", "Um molho de coentros.", "O padeiro chega cedo à padaria, e as padeiras também.",
    "Pus um fio de molho.", "Para remover manchas, o melhor será deixá-las de molho numa mistura de água.",
    # 0.4.5 (30 Nov 2026): o «o» tónico aberto de -olher, olhar, -ola, -ole e -olhe; o verbo molhar depois do sujeito
    "Ele escolhe, tu escolhes, eles escolhem; eu escolho, que ele escolha.", "Ela recolhe e acolhe; o gato encolhe-se; ele colhe.",
    "Para onde olhas? Eles olham. Olhe bem. Eu olho para o mar. Tenho um olho vermelho; ter olho para os detalhes.",
    "O pão está mole; a mola e a cola; ele cola o cartaz; uma sola, um gole, o fole; ele engole tudo.",
    "A cebola, o controle, um casal de rolas, a pedra que rola.", "Eu sempre molho o pão; molho-me na chuva; ponho molho a ferver; há molho a mais.",
    "O molho de amendoim; um molho de salsa; nos molhos de tomate.",
    "Perdeu o controle; está fora de controle; eu não tinha controle; que ele controle tudo; não se controle; que o controle bem.",
    "Um pudim de sêmola, uma pérola, uma ampola; que ele arrolhe a garrafa; a álgebra de Boole.",
    "Pus o feijão de molho; deixa a roupa de molho; estou de molho. Os poços, os caroços, os ossos, os jogos e os almoços.",
    "Uma sopa gostosa, umas crianças teimosas, uns dias chuvosos e um dia chuvoso; a esposa, a raposa e a Ana Barbosa.",
    # nomes e terras, e o «-el» final aberto
    "O Manuel e a Isabel foram a Beja, Barcelos e Penafiel.", "O Pedro Lopes e o Jorge Esteves moram em Torres Vedras.",
    "Um pastel, um papel e um quartel; ele e aquele.", "A Conceição foi a Viseu buscar as sementes.",
    # a 0.4.1 (28 Nov 2026): a grafia do Acordo lida como em Portugal, as consoantes ditas, o trema, os acentos que o
    # Acordo tirou, as contracções e os números com a vogal da base
    "A fatura do arquiteto e a direção do projeto.", "A seção de opção do adepto; a secção e o sector.",
    "Uma sequela frequente, cinquenta tranquilos, linguística bilingue.", "Um heroico asteroide com joias; eles leem.",
    "Os flavonoides e os carotenoides.", "A casa delas é daquela senhora, e deste lado qualquer um entra.",
    "Em 1942 custava 790 euros; às 19h17 e às 18h.", "Novecentos, setecentos, quatrocentos, oitocentos, oitenta.",
    "Dezassete, dezanove, setenta, noventa, sessenta e trezentos.", "O facto, o fato, o pacto e o pato.",
]

frases = [l for l in Path("pt-pt/frases-pt-pt.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
if "--todas" not in sys.argv:
    random.seed(23); frases = random.sample(frases, 600)
fora = []
for t in DIFICEIS + frases:
    try:
        p = phonemize(t); r = {"texto": t, "fonemas": pronuncia_pt.fonemas(t), "ids": list(p.ids), "acento": list(p.stress)}
    except NothingToPronounce:
        r = {"texto": t, "fonemas": pronuncia_pt.fonemas(t), "ids": None}
    except Exception as e:          # o Python não dá conta do texto: o JavaScript não tem de dar o mesmo
        print(f"saltada ({type(e).__name__}): {t!r}", file=sys.stderr); continue
    fora.append(r)
json.dump(fora, sys.stdout, ensure_ascii=False, indent=0)
