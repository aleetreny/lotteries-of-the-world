"""Qué campos de texto muestra la web y cómo se limpian antes de traducirlos o publicarlos."""
import hashlib, re
FIELDS = {
    "countries": ["cultural_tradition_summary", "legal_status_summary", "tax_notes", "notable_annual_event"],
    "historical_timeline": ["title", "description"],
    "famous_cases_dossier": ["title", "headline_stat", "narrative_summary", "statistical_or_economic_lesson"],
    "cultural_traditions_catalog": ["tradition_name", "calendar_timing", "numerology_or_ritual_details", "participation_notes"],
    "civic_projects_funded": ["project_name", "description", "year_or_span", "funding_lottery_or_operator"],
    "games": ["tradition_and_context"],
    "game_rule_regimes": ["change_notes"],
    "draw_hardware_and_rng": ["machine_manufacturer", "machine_model", "ball_material", "independent_audit_body", "known_hardware_changes"],
    "participation_and_demographics": ["demographic_profile_notes"],
    "lottery_regulation_and_governance": ["anonymity_notes", "key_statute_or_law"],
    "unclaimed_prizes_and_payout_rules": ["expired_funds_destination", "payout_options_summary"],
    "operators": ["beneficiary_notes"],
    "charity_and_postcode_lotteries": ["primary_beneficiaries", "cultural_and_economic_notes"],
    "prize_tiers": ["match_rule"],
    "archival_media_manifest": ["description"],
    "state_fiscal_capture": ["earmark_breakdown_notes"],
    "game_profitability_economics": ["game_or_category_name", "notes"],
}
_JUNK = re.compile(r"left null|\bnull\b|[a-z]+_[a-z]+_[a-z]+|\w_(usd|local|pct)\b", re.I)
def tidy(s):
    """Quita marcas internas del archivo ([...], nombres de columna) y espacios sobrantes."""
    s = re.sub(r"\[[^\]]*(?:\]|$)", "", str(s or "")).replace("`", "").replace("\u200b", "")
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(r"\s+([.,;:])", r"\1", " ".join(x for x in re.split(r"(?<=[.;])\s+", s) if not _JUNK.search(x)))
key = lambda s: hashlib.sha1(s.encode()).hexdigest()[:12]
