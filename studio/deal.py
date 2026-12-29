import sys, gen3 as G
from gen3 import GOLD, LIME, RED, WHITE, GREY, INK, ANTON, BLACK, BOLD, MED
q = lambda s: int(round(s * 4))
def tl(v):
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return (s[:-3] if s.endswith(",00") else s) + " TL"
def make(id_, cat, col, img, h, name1, name2, old, new, stamp, oldlabel, info, where, out, stills=None):
    cfg = dict(id=id_, tag="BUGÜNÜN FIRSATI", accent=col, words="deals/t_deal.json", audio="deals/beat.m4a", dur=12.5,
               out=out, nocap=True, scenes=[
        dict(at=0, col=col, els=[
            dict(k="txt", s="BUGÜNÜN FIRSATI", font=ANTON, size=118, c=WHITE, x=540, y=250),
            dict(k="pill", s=cat, font=BLACK, size=46, bg=col, fg=INK, x=540, y=370, padx=34, pady=14),
            dict(k="card", path=img, h=h, border=col, x=540, y=760, t=0.0),
            dict(k="stamp", s=stamp, size=72, c=RED, x=540, y=1640, at=q(2.6), rot=-4),
            dict(k="txt", s=oldlabel, font=BOLD, size=40, c=GREY, x=540, y=1210, at=q(1.2)),
            dict(k="txt", s=tl(old), font=ANTON, size=86, c=GREY, x=540, y=1290, at=q(1.2)),
            dict(k="line", xy=(540 - 200, 1292, 540 + 200, 1292), c=RED, w=9, at=q(1.6)),
            dict(k="count", v=1.0, fmt=lambda u: tl(round(old - (old - new) * u, 2)), size=176, c=col, x=540, y=1450, at=q(1.9), dur=0.9, stroke=4),
        ]),
        dict(at=q(6.5), col=col, els=[
            dict(k="txt", s=name1, font=BLACK, size=64, c=WHITE, x=540, y=280),
            dict(k="txt", s=name2, font=BOLD, size=42, c=GREY, x=540, y=355),
            dict(k="card", path=img, h=int(h * 0.85), border=col, x=540, y=720, t=0.0),
            dict(k="txt", s=tl(new), font=ANTON, size=150, c=col, x=540, y=1140, t=0.0, stroke=4),
        ] + [dict(k="pill", s=s_, font=BLACK, size=42, bg=WHITE if i % 2 == 0 else col, fg=INK, x=540, y=1300 + i * 100, t=0.3 + 0.35 * i) for i, s_ in enumerate(info)] + [
            dict(k="pill", s=where, font=BLACK, size=46, bg=RED, fg=WHITE, x=540, y=1300 + len(info) * 100 + 30, t=0.3 + 0.35 * len(info) + 0.3),
        ]),
    ])
    if stills:
        G.make(cfg, stills=stills)
    else:
        G.make(cfg)

DEALS = {
 "honor": dict(id_="d1", cat="ELEKTRONİK", col=LIME, img="deals/honor.png", h=500, name1="HONOR EARBUDS 4", name2="ANC kablosuz kulak içi kulaklık",
               old=3999, new=1999, stamp="RESMİ MAĞAZA: YARI FİYAT", oldlabel="Diğer satıcılarda", info=["Sepette %5 ile 1.999 TL", "Satıcı: HONOR Türkiye (resmi)"], where="TRENDYOL · Link profilde", out="deals/firsat_honor.mp4"),
 "molfix": dict(id_="d2", cat="ANNE & BEBEK", col=(120, 200, 255), img="deals/molfix.png", h=400, name1="MOLFIX 6 NUMARA", name2="Extra Large · 160 adet",
               old=1277.99, new=950.20, stamp="%26 İNDİRİM", oldlabel="Liste fiyatı", info=["Sepette fiyat · adet başı ≈5,9 TL", "Satıcı: Hayat · Pazarama"], where="Link profilde", out="deals/firsat_molfix.mp4"),
 "lrp": dict(id_="d3", cat="CİLT BAKIMI", col=GOLD, img="deals/lrp.png", h=500, name1="LA ROCHE-POSAY ANTHELIOS", name2="UVMune 400+ Anti-Dark Spots · 50 ml",
               old=852.90, new=829, stamp="90 GÜNÜN EN DÜŞÜĞÜ", oldlabel="Önceki fiyat", info=["Trendyol: son 90 günün en düşük fiyatı", "SPF50+ · lekeli ciltler için"], where="TRENDYOL · Link profilde", out="deals/firsat_lrp.mp4"),
}
if __name__ == "__main__":
    d = DEALS[sys.argv[1]]
    st = [float(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else None
    make(**d, stills=st)
