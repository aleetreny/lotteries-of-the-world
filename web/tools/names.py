"""Nombre visible de cada juego: el original, con sus tildes y eñes, sin el país delante ni aclaraciones."""
import re, unicodedata
fold = lambda s: "".join(c for c in unicodedata.normalize("NFD", s or "") if not unicodedata.combining(c)).lower()
strip = lambda s: re.sub(r"\s*\([^)]*\)", "", s or "").strip()
PRE = """Belgian|Belgium|Bulgaria|Benin LNB|Benin|Bermuda|Bahamas|Bhutan|Belarus Sport-Pari|Belarus|Belize|Cameroon PMUC|Cyprus OPAP|Cyprus|Curacao|Côte d'Ivoire|Czech|German|Danish|Dominica|Estonia|Finnish|FDJ|UK National Lottery|UK|Grenada NLA|Grenada|Georgia National Lottery|Georgia|Ghana|Greece OPAP|Greek|Guatemala|Guyana|Hong Kong|Honduras LOTO|Honduras|Croatia|Hungarian|Ireland|Irish|Israel|Iceland|Italian|Italy|Jamaica|Japan|Kenya|Cambodia|Saint Kitts & Nevis|Kazakhstan|Laos|Saint Lucia|Sri Lanka DLB|Lithuania|Luxembourg|Latvia|Morocco|North Macedonia|Mongolia|Malta National|Malta|Mauritius|Mozambique SOJOGO|Nigeria|Dutch|Norwegian|New Zealand|Papua New Guinea|PCSO|Polish|Portuguese|Paraguay|Romania|Serbia|Russia|Swedish|Singapore Pools|Slovenia|Slovakia TIPOS|Senegal LONASE|Senegal|Suriname|El Salvador|Sint Maarten|Togo LONATO|Turkey|Taiwan|Ukraine UNL|Ukraine|Uganda National Lottery|Uzbekistan|Saint Vincent & Grenadines|US Virgin Islands|Vietlott|Samoa|South Africa|Zambia|Zimbabwe|Azerbaijan|Armenia|Argentina|Austrian|Austria|Australian|Australia|Albania|Antigua & Barbuda|Antigua|Anguilla|Aruba|Barbados|Bangladesh|Bosnia|Burkina Faso|UAE|Algeria|Angola"""
FIX = {  # id: nombre, o [español, inglés]
    "es_el_nino": "El Niño", "es_el_gordo_navidad": "El Gordo de Navidad", "es_once_cupon": "Cupón de la ONCE",
    "cn_csl_pl3": "Pailie 3", "cn_csl_pl5": "Pailie 5", "cn_csl_qxc": "Qixingcai", "cn_cwl_3d": "Fucai 3D", "cn_cwl_kl8": "Kuaile 8", "cn_cwl_qlc": "Qilecai", "cn_dlt": "Daletou", "cn_ssq": "Shuangseqiu",
    "th_glo_lottery": ["Lotería del Gobierno", "Government Lottery"], "ru_russian_lotto": ["Loto Ruso", "Russian Lotto"], "ru_gosloto_4_20": "Sportloto 4/20", "ru_gosloto_5_36": "Sportloto 5/36", "ru_gosloto_6_45": "Sportloto 6/45", "ru_sportloto_7_49": "Sportloto 7/49",
    "in_kerala_state_lottery": ["Lotería de Kerala", "Kerala State Lottery"], "jo_charity_lotto": ["Lotería Benéfica", "Charity Lotto"], "et_medebegna_lotto": "Medebegna", "cr_loteria_nacional": "Lotería Nacional", "co_loterias_departamentales": ["Loterías departamentales", "Regional lotteries"],
    "bo_lonabol_loteria": "Lotería Nacional", "do_la_primera_loto5": "Loto 5", "do_leidsa_loto_mas": "Loto Leidsa", "do_leidsa_quiniela_pale": "Quiniela Palé", "do_loteria_nacional_quiniela": "Quiniela Lotería Nacional", "do_loteria_real_loto": "Loto Real",
    "ec_loteria_nacional": "Lotería Nacional", "ni_loteria_nacional": "Lotería Nacional", "pa_loteria_nacional_billetes": "Lotería Nacional", "fr_super_loto": "Super Loto", "gb_premium_bonds": "Premium Bonds", "hu_hatoslotto": "Hatoslottó", "hu_otoslotto": "Ötöslottó", "hu_skandinav_lotto": "Skandináv Lottó",
    "is_lotto": "Lottó", "it_lotto_ruote": "Gioco del Lotto", "kr_pension_720": ["Lotería de la Pensión 720+", "Pension Lottery 720+"], "nz_lotto_powerball": ["Lotto y Powerball", "Lotto and Powerball"], "pt_lotaria_classica": "Lotaria Clássica", "sg_toto": "Toto", "sk_euromiliony": "Euromilióny", "sk_keno_10": "Keno 10", "sk_loto": "Loto", "sk_loto_5_35": "Loto 5 z 35",
    "sv_lotra": "Lotra", "tr_milli_piyango": "Millî Piyango", "uy_loteria_uruguaya": "Lotería Uruguaya", "vn_xo_so_kien_thiet": "Xổ số kiến thiết", "vn_vietlott_lotto_535": "Lotto 5/35", "lv_dzokers": "Džokers", "hr_sve_ili_nista": "Sve ili Ništa", "lt_jega": "Jėga", "de_lotto_6aus49": "Lotto 6aus49", "de_super_6": "Super 6", "de_plus_5": "Plus 5",
    "fi_kaikki_tai_ei_mitaan": "Kaikki tai ei mitään", "pl_lotto": "Lotto", "ke_lotto": "Lotto", "ke_lotto_mega_jackpot": "Lotto Mega Jackpot", "gt_loteria_santa_lucia": "Lotería Santa Lucía", "hn_loteria_mayor": "Lotería Mayor", "cl_polla_loto": "Loto", "ch_swiss_lotto": "Swiss Lotto", "cw_korsou": "Wega di Number Kòrsou", "nl_staatsloterij": "Staatsloterij", "co_loteria_cruz_roja": "Lotería de la Cruz Roja", "mu_loto_6_40": "Loto", "mt_lotto": "Lotto", "ws_samoa_national_lotto": "National Lotto", "ph_2d_ez2": "2D Lotto (EZ2)", "ph_3d_swertres": "3D Lotto (Swertres)", "it_vincicasa": "VinciCasa", "py_quiniela_nacional": "Quiniela Nacional", "pr_loto_cash": "Loto Cash", "lb_loto_libanais": "Loto Libanais", "ae_lucky_day": "Lucky Day", "az_4_4": "Loto 4+4", "az_loto_6_40": "Loto 6/40", "ba_loto_6_39": "Loto 6/39", "ba_loto_7_39": "Loto 7/39", "mn_lotto_6_42": "Lotto 6/42", "zm_zambia_millions": "Zambia Millions", "hn_loto_super_premio": "Loto Super Premio", "ng_baba_ijebu_5_90": "Baba Ijebu", "au_powerball": "Powerball",
    "za_daily_lotto": "Daily Lotto", "za_daily_lotto_plus": "Daily Lotto Plus", "za_lotto": "Lotto", "za_lotto_plus_1": "Lotto Plus 1", "za_lotto_plus_2": "Lotto Plus 2", "za_powerball_plus": "PowerBall Plus", "us_fl_lotto": "Florida Lotto", "us_ar_lotto": "Arkansas Lotto", "jp_nenmatsu_jumbo": "Nenmatsu Jumbo", "sn_lonase_loto_5_90": "Loto 5/90", "my_sports_toto_4d": "Sports Toto 4D",
}
ACC = [(r"\bLoteria\b(?= (?:de|del|Nacional|Santa|Mayor|Uruguaya|Tradicional)\b)", "Lotería"), (r"\bMas\b", "Más"), (r"\bTachira\b", "Táchira")]
def show(g):
    i = g["game_id"]
    if FIX.get(i): return FIX[i]
    n, o = strip(g["game_name"]), strip(g.get("native_name")).split(" / ")[0].strip()
    if o and fold(o) == fold(n): n = o
    m = re.sub(rf"^(?:{PRE})\s+(?=\S)", "", n) if not i.startswith("us_") else n
    if o and fold(o) == fold(m): m = o
    if not i.startswith(("br_", "pt_")):
        for a, b in ACC: m = re.sub(a, b, m)
    m = re.sub(r"\b(KENO|EXTRA|BINGO|LOTTO)\b", lambda x: x[0].title(), m)
    return m[0].upper() + m[1:]
