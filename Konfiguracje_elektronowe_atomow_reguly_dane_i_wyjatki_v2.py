import math
from collections import OrderedDict

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Konfiguracje elektronowe atomów", page_icon="⚛️", layout="wide")

# Dane są jawnie rozdzielone: wynik reguły Madelunga i konfiguracja atlasu.
# Dla ciężkich atomów pojedynczy zapis może być uproszczeniem dominującego składnika stanu. Aplikacja dotyczy neutralnych,
# izolowanych atomów w stanie podstawowym, nie jonów ani atomów w związkach.

SYMBOLS = "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl Mc Lv Ts Og".split()
NAMES = "wodór hel lit beryl bor węgiel azot tlen fluor neon sód magnez glin krzem fosfor siarka chlor argon potas wapń skand tytan wanad chrom mangan żelazo kobalt nikiel miedź cynk gal german arsen selen brom krypton rubid stront itr cyrkon niob molibden technet ruten rod pallad srebro kadm ind cyna antymon tellur jod ksenon cez bar lantan cer prazeodym neodym promet samar europ gadolin terb dysproz holm erb tul iterb lutet hafn tantal wolfram ren osm iryd platyna złoto rtęć tal ołów bizmut polon astat radon frans rad aktyn tor protaktyn uran neptun pluton ameryk kiur berkel kaliforn einstein ferm mendelew nobel lorens rutherford dubn seaborg bohr has meitner darmstadt roentgen kopernik nihon flerow moskow liwermor tenes oganeson".split()

CAPACITY = {"s":2,"p":6,"d":10,"f":14}
ORDER = ["1s","2s","2p","3s","3p","4s","3d","4p","5s","4d","5p","6s","4f","5d","6p","7s","5f","6d","7p"]
NOBLE = {2:"He",10:"Ne",18:"Ar",36:"Kr",54:"Xe",86:"Rn"}
CORE_Z = {"He":2,"Ne":10,"Ar":18,"Kr":36,"Xe":54,"Rn":86}

# Odstępstwa od mechanicznego zapełniania według n+l. Podano końcową obsadę
# podpowłok poza rdzeniem. Dla pierwiastków ciężkich zapis pojedynczej konfiguracji
# może być przybliżeniem dominującego składnika funkcji stanu.
OVERRIDES = {
 24:{"3d":5,"4s":1}, 29:{"3d":10,"4s":1},
 41:{"4d":4,"5s":1}, 42:{"4d":5,"5s":1}, 44:{"4d":7,"5s":1},
 45:{"4d":8,"5s":1}, 46:{"4d":10,"5s":0}, 47:{"4d":10,"5s":1},
 57:{"4f":0,"5d":1,"6s":2}, 58:{"4f":1,"5d":1,"6s":2},
 64:{"4f":7,"5d":1,"6s":2}, 78:{"5d":9,"6s":1}, 79:{"5d":10,"6s":1},
 89:{"5f":0,"6d":1,"7s":2}, 90:{"5f":0,"6d":2,"7s":2},
 91:{"5f":2,"6d":1,"7s":2}, 92:{"5f":3,"6d":1,"7s":2},
 93:{"5f":4,"6d":1,"7s":2}, 96:{"5f":7,"6d":1,"7s":2},
 103:{"5f":14,"6d":0,"7s":2,"7p":1},
 110:{"6d":9,"7s":1}, 111:{"6d":10,"7s":1},
}

EXCEPTION_NOTE = {
 24:"Blisko leżące konfiguracje 3d/4s; nie redukujemy wyjaśnienia do sloganu o półpełnej d.",
 29:"Bilans całkowitej energii sprzyja 3d¹⁰4s¹.",
 41:"Pierwszy szereg 4d: rozległe 4d i małe różnice energii 4d/5s.",
 42:"Konfiguracja 4d⁵5s¹ jest niższa od prostego 4d⁴5s².",
 44:"Stan podstawowy 4d⁷5s¹; prosta reguła diagonalna zawodzi.",
 45:"Stan podstawowy 4d⁸5s¹.",
 46:"Pallad ma zapełnioną 4d¹⁰ i pustą 5s w zapisie stanu podstawowego.",
 47:"Srebro: 4d¹⁰5s¹.",
 57:"Lantan: dominująco 5d¹6s², bez elektronu 4f.",
 58:"Cer: bliskie 4f i 5d; zapis 4f¹5d¹6s².",
 64:"Gadolin: udział 5d¹ obok 4f⁷6s².",
 78:"Platyna: 5d⁹6s¹; ważne małe różnice energii i efekty relatywistyczne.",
 79:"Złoto: 5d¹⁰6s¹; efekty relatywistyczne są istotne.",
 89:"Aktyn: 6d¹7s².", 90:"Tor: 6d²7s² w dominującym zapisie.",
 91:"Protaktyn: 5f²6d¹7s².", 92:"Uran: 5f³6d¹7s².",
 93:"Neptun: 5f⁴6d¹7s².", 96:"Kiur: 5f⁷6d¹7s².",
 103:"Lorens: współczesny zapis 5f¹⁴7s²7p¹; historyczne tablice często podawały 6d¹.",
 110:"Darmstadt: konfiguracja ciężkiego atomu ma charakter przewidywany/modelowy.",
 111:"Roentgen: konfiguracja ciężkiego atomu ma charakter przewidywany/modelowy.",
}

HELP = {
 "aufbau":"Zasada Aufbau mówi o minimalizacji całkowitej energii stanu podstawowego. Nie jest tym samym co mechaniczna reguła n+l.",
 "madelung":"Reguła Madelunga porządkuje podpowłoki według n+l, a przy remisie według mniejszego n. Jest przybliżoną regułą przewidywania, a nie uniwersalnym prawem energii.",
 "diagram":"Diagram pudełkowy jest konstruowany zgodnie z Paulim i Hundem wewnątrz każdej podpowłoki. Nie przedstawia sprzężeń pełnego termu atomowego.",
}


def madelung_config(Z):
    remaining=Z; cfg=OrderedDict()
    for orb in ORDER:
        take=min(CAPACITY[orb[1]],remaining)
        if take>0: cfg[orb]=take
        remaining-=take
        if remaining<=0: break
    return cfg


def apply_overrides(Z,cfg):
    out=OrderedDict(cfg)
    for orb,count in OVERRIDES.get(Z,{}).items():
        if count==0: out.pop(orb,None)
        else: out[orb]=count
    return OrderedDict((o,out[o]) for o in ORDER if o in out and out[o]>0)


def reference_config(Z):
    return apply_overrides(Z,madelung_config(Z))


def shell_sorted_items(cfg, reverse_shell=False):
    """Porządkuje konfigurację powłokami: najwyższe n po prawej w zapisie,
    a na górze diagramu pudełkowego."""
    key=lambda kv:(int(kv[0][0]), "spdf".index(kv[0][1]))
    return sorted(cfg.items(), key=key, reverse=reverse_shell)


def full_string(cfg):
    return " ".join(f"{o}{v}" for o,v in shell_sorted_items(cfg))


def shorthand(cfg,Z):
    core=max([z for z in NOBLE if z<Z],default=0)
    if core==0:return full_string(cfg)
    core_cfg=reference_config(core)
    tail=[]
    for o,v in shell_sorted_items(cfg):
        if core_cfg.get(o,0)!=v: tail.append(f"{o}{v}")
    return f"[{NOBLE[core]}] "+" ".join(tail)


def electron_count(cfg): return sum(cfg.values())


def diff_text(pred,ref):
    parts=[]
    for orb in ORDER:
        a=pred.get(orb,0); b=ref.get(orb,0)
        if a!=b: parts.append(f"{orb}: {a}→{b}")
    return "; ".join(parts) if parts else "brak różnicy"


def period_block(Z,cfg):
    last=max(cfg.keys(),key=lambda o:ORDER.index(o))
    return last[1]


def hund_boxes(count,letter):
    nbox={"s":1,"p":3,"d":5,"f":7}[letter]
    boxes=[[] for _ in range(nbox)]
    for i in range(min(count,nbox)): boxes[i].append("↑")
    for i in range(max(0,count-nbox)): boxes[i].append("↓")
    return boxes


def boxes_html(cfg,only_outer=False):
    # Najwyższa powłoka jest na górze; wszystkie pudełka mają cztery krawędzie.
    shown=shell_sorted_items(cfg, reverse_shell=True)
    if only_outer: shown=shown[:5]
    colors={"s":"#38bdf8","p":"#22c55e","d":"#f97316","f":"#a78bfa"}
    items=[]
    for orb,count in shown:
        boxes=hund_boxes(count,orb[1])
        inner="".join(
            f"<span style='display:inline-flex;width:42px;height:48px;box-sizing:border-box;"
            f"border:2px solid {colors[orb[1]]};align-items:center;justify-content:center;"
            f"font-size:24px;line-height:1;margin:3px'>{''.join(b) or '&nbsp;'}</span>" for b in boxes
        )
        items.append(f"<div style='margin:10px 0;white-space:nowrap'><b style='display:inline-block;width:48px'>{orb}<sup>{count}</sup></b>{inner}</div>")
    return "<div style='padding:10px 4px'>"+"".join(items)+"</div>"


def compare_config_html(pred,ref):
    """Dwie konfiguracje w wierszach, odpowiadające podpowłoki dokładnie pod sobą."""
    orbitals=sorted(set(pred)|set(ref), key=lambda o:(int(o[0]),"spdf".index(o[1])))
    changed={o for o in orbitals if pred.get(o,0)!=ref.get(o,0)}
    def row(label,cfg,color):
        cells=[]
        for o in orbitals:
            v=cfg.get(o,0)
            text=f"{o}<sup>{v}</sup>" if v else "—"
            style=(f"color:{color};font-weight:800;background:rgba(255,255,255,.07);" if o in changed else "color:#e5e7eb;")
            cells.append(f"<span style='display:inline-flex;width:64px;min-width:64px;height:38px;align-items:center;justify-content:center;{style}border-radius:6px;margin:2px'>{text}</span>")
        return f"<div style='display:flex;align-items:center'><b style='width:165px;min-width:165px'>{label}</b>{''.join(cells)}</div>"
    legend=("<div style='margin-top:8px;color:#cbd5e1;font-size:.92rem'>"
            "Czerwony: obsadzenia przewidywane przez regułę n+l, które wymagają korekty. "
            "Zielony: odpowiadające im obsadzenia w konfiguracji atlasu.</div>") if changed else ""
    return "<div style='overflow-x:auto;padding:10px;background:#07111f;border-radius:10px'>"+row("Przewidywanie n+l",pred,"#fb7185")+row("Konfiguracja atlasu",ref,"#4ade80")+legend+"</div>"


def intro(title,text,goals):
    st.header(title);st.info(text);st.markdown("**Po pracy z panelem student powinien:**");st.markdown("\n".join(f"- {g}" for g in goals))

# Zbuduj atlas i wykonaj samokontrolę integralności.
ATLAS=[]
for Z,(sym,name) in enumerate(zip(SYMBOLS,NAMES),start=1):
    pred=madelung_config(Z);ref=reference_config(Z)
    ATLAS.append({"Z":Z,"symbol":sym,"nazwa":name,"przewidywana":full_string(pred),"referencyjna":full_string(ref),"skrócona":shorthand(ref,Z),"odstępstwo":pred!=ref,"różnica":diff_text(pred,ref),"blok":period_block(Z,ref)})
assert len(ATLAS)==118 and all(electron_count(reference_config(z))==z for z in range(1,119))
DF=pd.DataFrame(ATLAS)

st.title("⚛️ Konfiguracje elektronowe atomów — reguły, dane i wyjątki")
st.caption("Neutralne atomy w stanie podstawowym: zasada Aufbau, reguła Madelunga, diagramy pudełkowe, konfiguracje referencyjne i atlas odstępstw Z=1–118.")
st.warning("Aplikacja dotyczy izolowanych neutralnych atomów. Konfiguracje jonów, stany wzbudzone i konfiguracje w związkach chemicznych będą osobnym etapem. Dla najcięższych atomów pojedynczy zapis konfiguracji może być uproszczeniem.")

t1,t2,t3,t4,t5,t6=st.tabs(["1. Aufbau i n+l","2. Konstruktor atomu","3. Reguła kontra dane","4. Atlas wyjątków","5. Atlas Z=1–118","6. Ćwiczenia"])

with t1:
    intro(
        "Zasada Aufbau i reguła Madelunga — dwa różne pojęcia",
        "Zasada Aufbau opisuje cel fizyczny: w stanie podstawowym elektrony tworzą konfigurację o najniższej dostępnej energii całego atomu. Reguła Madelunga (reguła n+l, nazywana też regułą Klechowskiego lub diagonalną) jest praktycznym, empirycznym sposobem przewidywania kolejności zapełniania podpowłok.",
        ["odróżniać zasadę Aufbau od reguły Madelunga","stosować regułę n+l","rozumieć, dlaczego przewidywanie może różnić się od konfiguracji atlasu"]
    )
    c1,c2=st.columns(2)
    with c1:
        st.subheader("Zasada Aufbau — budowanie stanu podstawowego")
        st.markdown("- Elektrony zajmują dostępne stany tak, aby **energia całego atomu była możliwie najniższa**.\n- Zasada dotyczy wyniku energetycznego, a nie jednej niezmiennej tabeli energii orbitali.\n- Gdy prosta reguła przewidywania zawodzi, zasada Aufbau nadal wskazuje rzeczywisty stan o najniższej energii.")
    with c2:
        st.subheader("Reguła Madelunga — praktyczny algorytm")
        st.markdown("- Najpierw porównujemy sumę **n+l**.\n- Mniejsza wartość n+l oznacza wcześniejsze zapełnianie.\n- Przy jednakowym n+l pierwszeństwo ma podpowłoka o mniejszym n.\n- Przykład: 4s ma n+l=4, a 3d ma n+l=5, więc przewidywanie umieszcza 4s wcześniej.")
    st.warning("Reguła Madelunga jest przybliżoną regułą empiryczną. Rzeczywista energia zależy także od oddziaływań między elektronami, penetracji, ekranowania, korelacji elektronowej i — szczególnie dla ciężkich atomów — efektów relatywistycznych.")
    st.markdown("### Dlaczego zasada i reguła nie są tym samym?")
    st.markdown("1. **Odstępstwa:** dla części pierwiastków, np. Cr, Cu i Pd, wynik n+l różni się od konfiguracji stanu podstawowego.\n2. **Energia całego stanu:** konfiguracji nie wyznacza proste dodawanie nieruchomych energii pojedynczych podpowłok.\n3. **Jonizacja:** reguła n+l opisuje przewidywane zapełnianie neutralnych atomów, ale nie wyznacza mechanicznie kolejności usuwania elektronów z kationów.")

    rows=[]
    for o in ORDER:
        n=int(o[0]);l="spdf".index(o[1]);rows.append({"podpowłoka":o,"n":n,"l":l,"n+l":n+l,"pojemność":CAPACITY[o[1]],"kolejność":ORDER.index(o)+1})
    data=pd.DataFrame(rows)
    palette={0:"#38bdf8",1:"#22c55e",2:"#f97316",3:"#a78bfa"}
    fig=go.Figure()
    # Strzałki pokazują rzeczywistą kolejność przechodzenia między podpowłokami.
    coords={r["podpowłoka"]:(r["n+l"],r["n"]) for r in rows}
    for a,b in zip(ORDER[:-1],ORDER[1:]):
        x0,y0=coords[a];x1,y1=coords[b]
        fig.add_annotation(x=x1,y=y1,ax=x0,ay=y0,xref="x",yref="y",axref="x",ayref="y",
                           showarrow=True,arrowhead=3,arrowsize=1.15,arrowwidth=1.7,arrowcolor="#f8fafc",opacity=.75)
    fig.add_trace(go.Scatter(x=data["n+l"],y=data["n"],mode="markers+text",text=data["podpowłoka"],textposition="top center",
        marker=dict(size=18,color=[palette[x] for x in data["l"]],line=dict(color="#e5e7eb",width=1)),
        customdata=data[["l","pojemność","kolejność"]],hovertemplate="%{text}<br>n=%{y}, n+l=%{x}<br>l=%{customdata[0]}<br>pojemność=%{customdata[1]}<br>kolejność=%{customdata[2]}<extra></extra>"))
    fig.update_layout(height=560,xaxis_title="n+l",yaxis_title="n",paper_bgcolor="#07111f",plot_bgcolor="#07111f",font=dict(color="#e5e7eb"),margin=dict(l=30,r=20,t=30,b=30))
    st.plotly_chart(fig,width="stretch",config={"displaylogo":False})
    st.caption("Białe strzałki przedstawiają kolejność przewidywanego zapełniania według reguły Madelunga. Wykres nie jest pomiarem energii podpowłok.")
    st.dataframe(data,width="stretch",hide_index=True,column_config={
        "n":st.column_config.NumberColumn("n",help="Główna liczba kwantowa."),
        "l":st.column_config.NumberColumn("l",help="Poboczna liczba kwantowa: s=0, p=1, d=2, f=3."),
        "n+l":st.column_config.NumberColumn("n+l",help="Suma używana w regule Madelunga."),
        "pojemność":st.column_config.NumberColumn("pojemność",help="Maksymalna liczba elektronów w podpowłoce.")})
    q=st.radio("Które stwierdzenie jest poprawne?",[
        "Reguła n+l jest dokładnym prawem energii każdego atomu",
        "Aufbau opisuje dążenie do najniższej energii, a n+l jest przybliżoną regułą przewidywania",
        "Każde odstępstwo jest błędem danych"],index=None,key="quiz1",help="Wybierz odpowiedź po przeczytaniu porównania obu pojęć.")
    if q:st.success("Poprawnie." if q.startswith("Aufbau") else "Zasada minimalizacji energii i reguła przewidywania nie są tym samym.")

with t2:
    intro("Konstruktor konfiguracji neutralnego atomu","Wybierz pierwiastek. Aplikacja porównuje wynik reguły n+l z konfiguracją atlasu i pokazuje diagram pudełkowy końcowych podpowłok.",["czytać zapis pełny i skrócony","rozpoznawać odstępstwo","interpretować diagram pudełkowy"])
    c1,c2=st.columns([1,2])
    Z=c1.slider("Liczba atomowa Z",1,118,1,help="Neutralny atom ma Z protonów i Z elektronów. Suwak rozpoczyna się od wodoru, Z=1.")
    row=DF.iloc[Z-1];ref=reference_config(Z);pred=madelung_config(Z)
    c1.metric("Pierwiastek",f"{row.symbol} — {row.nazwa}",help="Symbol i polska nazwa wybranego pierwiastka.")
    c1.metric("Blok",row.blok,help="Blok wynika z podpowłoki odróżniającej przyjętą konfigurację atomu.")
    c2.subheader("Porównanie konfiguracji")
    c2.markdown(compare_config_html(pred,ref),unsafe_allow_html=True)
    c2.markdown(f"**Zapis skrócony konfiguracji atlasu:** `{row.skrócona}`")
    c2.caption("Znak w nawiasie kwadratowym zastępuje całkowicie zapełniony rdzeń odpowiedniego gazu szlachetnego.")
    if row.odstępstwo:
        c2.warning(f"Różnica: {row.różnica}\n\n{EXCEPTION_NOTE.get(Z,'Różnica wynika z bilansu energii blisko leżących konfiguracji.')}" )
    else:c2.success("Dla tego pierwiastka przewidywanie n+l jest zgodne z konfiguracją atlasu.")
    st.subheader("Diagram pudełkowy — najwyższa powłoka na górze")
    st.markdown(boxes_html(ref,True),unsafe_allow_html=True)
    st.info("Każdy zamknięty kwadrat oznacza jeden orbital. Strzałki pokazują elektrony i ich rzuty spinu. W obrębie podpowłoki zastosowano zakaz Pauliego i regułę Hunda. Najwyższa powłoka jest przedstawiana na górze, a w zapisie konfiguracji podpowłoki są grupowane powłokami, z najwyższym n po prawej stronie.")

with t3:
    intro("Porównanie reguły z konfiguracją referencyjną","W tej zakładce wybierasz zakres Z i obserwujesz, gdzie mechaniczny algorytm n+l różni się od zapisu stanu podstawowego.",["wyszukiwać odstępstwa","grupować je według bloków","unikać jednej uproszczonej przyczyny"])
    zrange=st.slider("Zakres liczb atomowych",1,118,(1,86),help="Wybierz fragment atlasu do porównania konfiguracji przewidywanych i atlasowych.")
    subset=DF[(DF.Z>=zrange[0])&(DF.Z<=zrange[1])].copy()
    only=st.toggle("Pokaż tylko odstępstwa",True,help="Po włączeniu tabela ukrywa przypadki zgodne z regułą n+l.")
    if only:subset=subset[subset.odstępstwo]
    st.dataframe(subset[["Z","symbol","nazwa","skrócona","różnica"]].style.apply(lambda r:["background-color:#4b1f1f" if bool(subset.loc[r.name,"odstępstwo"]) else "background-color:#173d2a"]*len(r),axis=1),width="stretch",hide_index=True)
    fig=go.Figure(go.Bar(x=["zgodne","odstępstwa"],y=[len(DF[(DF.Z>=zrange[0])&(DF.Z<=zrange[1])&(~DF.odstępstwo)]),len(DF[(DF.Z>=zrange[0])&(DF.Z<=zrange[1])&(DF.odstępstwo)])],marker_color=["#22c55e","#f97316"],textposition="outside",texttemplate="%{y}"))
    fig.update_layout(height=360,yaxis_title="liczba pierwiastków",paper_bgcolor="#07111f",plot_bgcolor="#07111f",font=dict(color="#e5e7eb"))
    st.plotly_chart(fig,width="stretch",config={"displaylogo":False})
    st.warning("Wyjątki nie są rodziną o jednej prostej przyczynie. Wpływają na nie energia wymiany, odpychanie, korelacja elektronowa, penetracja, bliskie energie ns/(n−1)d/(n−2)f oraz efekty relatywistyczne.")

with t4:
    intro("Atlas odstępstw","Odstępstwa są uporządkowane według obszaru układu okresowego. Każdy wpis pokazuje przewidywanie, konfigurację atlasu i komentarz.",["znać pełny zestaw odstępstw w zakresie atlasu","rozpoznawać bliskie podpowłoki","rozumieć ograniczenia pojedynczego zapisu dla ciężkich atomów"])
    group=st.selectbox("Grupa",["wszystkie","3d","4d","lantanowce","5d","aktynowce","superciężkie"],help="Filtr porządkuje odstępstwa według obszaru układu okresowego; nie oznacza jednej wspólnej przyczyny.")
    ranges={"3d":(21,30),"4d":(39,48),"lantanowce":(57,71),"5d":(72,80),"aktynowce":(89,103),"superciężkie":(104,118)}
    exceptions=DF[DF.odstępstwo].copy()
    if group!="wszystkie":
        a,b=ranges[group];exceptions=exceptions[(exceptions.Z>=a)&(exceptions.Z<=b)]
    for _,r in exceptions.iterrows():
        st.subheader(f"{int(r.Z)}. {r.symbol} — {r.nazwa}")
        st.code(f"n+l:   {r.przewidywana}\natlas: {r.referencyjna}\nzmiana: {r.różnica}")
        st.info(EXCEPTION_NOTE.get(int(r.Z),"Konfiguracja przewidywana/modelowa; ciężkie atomy mogą wymagać opisu mieszaniem konfiguracji."))
    st.warning("Dla części aktynowców i superciężkich pierwiastków pojedynczy zapis konfiguracji jest uproszczeniem. Funkcja stanu może zawierać znaczące udziały wielu konfiguracji.")

with t5:
    intro("Atlas neutralnych atomów Z=1–118","Tabela przedstawia konfigurację atlasu, blok oraz informację o odstępstwie od reguły n+l. Możesz filtrować według symbolu i bloku.",["wyszukiwać konfigurację","rozpoznawać odstępstwa","kontrolować sumę elektronów"])
    search=st.text_input("Szukaj po symbolu, nazwie lub Z",help="Przykłady: Fe, żelazo, 26")
    block=st.multiselect("Blok",["s","p","d","f"],default=["s","p","d","f"],help="Ogranicz tabelę do wybranych bloków układu okresowego.")
    atlas=DF[DF.blok.isin(block)].copy()
    if search:
        s=search.strip().lower();atlas=atlas[atlas.apply(lambda r:s in str(r.Z) or s in r.symbol.lower() or s in r.nazwa.lower(),axis=1)]
    st.dataframe(atlas[["Z","symbol","nazwa","skrócona","blok","odstępstwo"]].style.apply(lambda r:["background-color:#4b1f1f" if bool(r["odstępstwo"]) else "background-color:#173d2a"]*len(r),axis=1),width="stretch",hide_index=True,column_config={"odstępstwo":st.column_config.CheckboxColumn("odstępstwo",help="Zaznaczenie oznacza różnicę względem mechanicznego wyniku reguły n+l.")})
    st.download_button("Pobierz atlas CSV",atlas.drop(columns=["status"],errors="ignore").to_csv(index=False).encode("utf-8-sig"),"atlas_konfiguracji_Z1-118.csv","text/csv",width="stretch",help="Pobierz aktualnie przefiltrowany atlas w formacie CSV.")
    st.info("Kontrola wewnętrzna aplikacji sprawdza, że suma obsadzeń w każdej konfiguracji jest równa Z.")

with t6:
    intro("Ćwiczenia i krytyczne myślenie","Zadania sprawdzają nie tylko zapis konfiguracji, ale także rozumienie statusu modelu i danych.",["stosować n+l","rozpoznawać wyjątki","wyjaśniać ograniczenia konfiguracji"])
    st.subheader("Ćwiczenie 1 — przewidywanie")
    exZ=st.slider("Z atomu",1,54,19,key="exZ",help="Wybierz neutralny atom do ćwiczenia z reguły n+l.")
    answer=st.text_input("Wpisz ostatnią obsadzaną podpowłokę według n+l, np. 4s1",help="Wpisz symbol podpowłoki i liczbę elektronów, bez spacji.")
    pred=madelung_config(exZ);last=list(pred.items())[-1];correct=f"{last[0]}{last[1]}"
    if st.button("Sprawdź ćwiczenie 1"):
        st.success("Poprawnie." if answer.replace("^","").replace(" ","")==correct else f"Przewidywanie kończy się na {correct}.")
    st.subheader("Ćwiczenie 2 — Cr i Cu")
    q=st.radio("Które pary są konfiguracjami atlasu?",["Cr 3d4 4s2; Cu 3d9 4s2","Cr 3d5 4s1; Cu 3d10 4s1","Cr 3d6; Cu 3d10 4s2"],index=None,key="ex2")
    if q:st.success("Poprawnie." if q.startswith("Cr 3d5") else "Porównaj z atlasem wyjątków.")
    st.subheader("Ćwiczenie 3 — pallad")
    q2=st.radio("Który zapis odpowiada Pd?",["[Kr] 4d8 5s2","[Kr] 4d9 5s1","[Kr] 4d10"],index=None,key="ex3")
    if q2:st.success("Poprawnie: w zapisie podstawowym 5s jest puste." if q2.endswith("4d10") else "Pallad jest szczególnie wyraźnym odstępstwem szeregu 4d.")

st.markdown("---")
st.header("Zakres i źródła danych")
st.info("Konfiguracje H–U oparto na zestawieniu NIST wykorzystywanym w obliczeniach struktury elektronowej. Dla najcięższych atomów pojedynczy zapis może być uproszczeniem; szczegółowe poziomy, składniki konfiguracji i niepewności należy sprawdzać w NIST ASD.")
st.warning("Aplikacja nie traktuje konfiguracji jako niezmiennej cechy atomu w każdym środowisku. Zapis dotyczy neutralnego atomu gazowego w stanie podstawowym. W cząsteczce, krysztale, kompleksie lub jonie opis orbitalny i obsadzenie mogą być inne.")
